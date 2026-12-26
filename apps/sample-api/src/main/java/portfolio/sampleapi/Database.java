package portfolio.sampleapi;

import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.sql.Statement;
import java.time.Duration;
import java.time.Instant;
import java.util.Arrays;
import java.util.Properties;
import software.amazon.awssdk.auth.credentials.DefaultCredentialsProvider;
import software.amazon.awssdk.regions.Region;
import software.amazon.awssdk.services.rds.RdsUtilities;
import software.amazon.awssdk.services.rds.model.GenerateAuthenticationTokenRequest;

/**
 * Vault dynamic authentication checks the projected credential pair before every
 * readiness decision. An open session cannot establish lease freshness.
 *
 * <p>IAM database authentication (database_access client TLS contract): a short-lived
 * token signed with the Pod Identity credentials is the password, and the connection
 * uses TLS with full certificate and host name verification. The master secret is
 * never used. The readiness result is cached so probes do not open a connection each
 * time.
 *
 * <p>Connection lifecycle (pass 7): one connection is reused while it is valid and
 * younger than {@link #MAX_LIFETIME}. An IAM token is accepted only when a connection
 * is opened and is valid for 15 minutes (RDS IAM authentication), so the connection is
 * re-opened with a fresh token before that and after any failure; an open session is
 * not cut when its token expires. Closing is idempotent and runs on shutdown.
 */
public final class Database {

  public enum AuthMode { IAM, VAULT_DYNAMIC }

  static final Path CREDENTIAL_DIR = Path.of("/mnt/db-credentials");

  public record Settings(String host, int port, String name, String user, String region,
                         Path sslRootCert, AuthMode authMode, Path credentialDir) {
    public Settings(String host, int port, String name, String user, String region, Path sslRootCert) {
      this(host, port, name, user, region, sslRootCert, AuthMode.IAM, null);
    }

    public Settings {
      if (authMode == AuthMode.IAM) {
        if (user == null || user.isBlank() || region == null || region.isBlank() || credentialDir != null) {
          throw new IllegalArgumentException("Invalid IAM database settings");
        }
      } else if (authMode != AuthMode.VAULT_DYNAMIC || user != null || region != null
          || !CREDENTIAL_DIR.equals(credentialDir)) {
        throw new IllegalArgumentException("Invalid dynamic database settings");
      }
    }
  }

  /** Seam for tests: produces a JDBC connection or throws. */
  @FunctionalInterface
  public interface Connector {
    Connection connect() throws SQLException;
  }

  static final Duration CACHE = Duration.ofSeconds(15);
  static final Duration MAX_LIFETIME = Duration.ofMinutes(10);
  static final int LOGIN_TIMEOUT_SECONDS = 5;

  private final Connector connector;
  private final Settings dynamic;
  private byte[] fingerprint;
  private Instant lastProbe;
  private volatile Instant checkedAt = Instant.EPOCH;
  private volatile boolean lastResult;
  private Connection current;
  private Instant openedAt = Instant.EPOCH;

  public Database(Connector connector) {
    this.connector = connector;
    this.dynamic = null;
  }

  private Database(Settings settings) {
    this.connector = null;
    this.dynamic = settings;
  }

  String authLabel() {
    return dynamic == null ? "iam-auth" : "vault-dynamic";
  }

  public static Database vaultDynamicAuthenticated(Settings s) {
    if (s.authMode() != AuthMode.VAULT_DYNAMIC) {
      throw new IllegalArgumentException("Dynamic database settings required");
    }
    return new Database(s);
  }

  public static Database iamAuthenticated(Settings s) {
    if (s.authMode() != AuthMode.IAM) {
      throw new IllegalArgumentException("IAM database settings required");
    }
    RdsUtilities utilities = RdsUtilities.builder()
        .region(Region.of(s.region()))
        .credentialsProvider(DefaultCredentialsProvider.builder().build())
        .build();
    return new Database(() -> {
      String token = utilities.generateAuthenticationToken(GenerateAuthenticationTokenRequest.builder()
          .hostname(s.host())
          .port(s.port())
          .username(s.user())
          .build());
      return open(s, s.user(), token);
    });
  }

  private static Connection open(Settings s, String user, String password) throws SQLException {
    Properties props = new Properties();
    props.setProperty("user", user);
    props.setProperty("password", password);
    props.setProperty("ssl", "true");
    props.setProperty("sslmode", "verify-full");
    props.setProperty("sslrootcert", s.sslRootCert().toString());
    props.setProperty("loginTimeout", Integer.toString(LOGIN_TIMEOUT_SECONDS));
    props.setProperty("connectTimeout", Integer.toString(LOGIN_TIMEOUT_SECONDS));
    props.setProperty("socketTimeout", "10");
    props.setProperty("ApplicationName", "sample-api");
    String url = "jdbc:postgresql://" + s.host() + ":" + s.port() + "/" + s.name();
    return DriverManager.getConnection(url, props);
  }

  private static final class Snapshot {
    private final String username;
    private final String password;
    private final byte[] fingerprint;

    private Snapshot(Path generation) throws IOException {
      MessageDigest digest;
      try {
        digest = MessageDigest.getInstance("SHA-256");
      } catch (NoSuchAlgorithmException e) {
        throw new IllegalStateException("Credential digest unavailable");
      }
      username = readField(generation.resolve("username"), 63, digest);
      password = readField(generation.resolve("password"), 8192, digest);
      fingerprint = digest.digest();
    }

    private static String readField(Path file, int limit, MessageDigest digest) throws IOException {
      if (!Files.isRegularFile(file, LinkOption.NOFOLLOW_LINKS)) {
        throw new IOException("Invalid credential file");
      }
      byte[] bytes = new byte[limit + 1];
      try (InputStream in = Files.newInputStream(file, LinkOption.NOFOLLOW_LINKS)) {
        int size = in.readNBytes(bytes, 0, bytes.length);
        if (size == 0 || size > limit) {
          throw new IOException("Invalid credential length");
        }
        String value = StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(bytes, 0, size)).toString();
        if (value.isBlank() || value.indexOf('\0') >= 0 || value.indexOf('\r') >= 0
            || value.indexOf('\n') >= 0) {
          throw new IOException("Invalid credential field");
        }
        digest.update(ByteBuffer.allocate(Integer.BYTES).putInt(size).array());
        digest.update(bytes, 0, size);
        return value;
      } finally {
        Arrays.fill(bytes, (byte) 0);
      }
    }
  }

  private static Path generation(Path root) throws IOException {
    Path directory = root.resolve("..data").toRealPath();
    if (!root.equals(directory.getParent()) || !Files.isDirectory(directory, LinkOption.NOFOLLOW_LINKS)) {
      throw new IOException("Invalid projected volume generation");
    }
    return directory;
  }

  private static Snapshot readSnapshot(Path mount) throws IOException {
    Path root = mount.toRealPath();
    for (int attempt = 0; attempt < 2; attempt++) {
      Path before = generation(root);
      Snapshot snapshot;
      try {
        snapshot = new Snapshot(before);
      } catch (IOException e) {
        // AtomicWriter may have removed the old generation during the read.
        if (attempt == 0 && !before.equals(generation(root))) {
          continue;
        }
        throw e;
      }
      if (before.equals(generation(root))) {
        return snapshot;
      }
    }
    throw new IOException("Unstable credential projection");
  }

  private boolean dynamicReady(Instant now) {
    try {
      Snapshot snapshot = readSnapshot(dynamic.credentialDir());
      if (current != null) {
        if (now.isBefore(lastProbe) || now.isBefore(openedAt) || now.isBefore(checkedAt)
            || Duration.between(openedAt, now).compareTo(MAX_LIFETIME) >= 0
            || !MessageDigest.isEqual(fingerprint, snapshot.fingerprint)) {
          disconnect();
        } else if (Duration.between(checkedAt, now).compareTo(CACHE) < 0) {
          lastProbe = now;
          return lastResult;
        } else if (!current.isValid(LOGIN_TIMEOUT_SECONDS)) {
          disconnect();
        }
      }
      if (current == null) {
        current = open(dynamic, snapshot.username, snapshot.password);
        openedAt = now;
        fingerprint = snapshot.fingerprint;
      }
      try (Statement st = current.createStatement()) {
        st.setQueryTimeout(LOGIN_TIMEOUT_SECONDS);
        lastResult = st.execute("SELECT 1");
      }
      if (!lastResult) {
        close();
        return false;
      }
      lastProbe = now;
      checkedAt = now;
      return true;
    } catch (IOException | SQLException | RuntimeException e) {
      System.err.println("database readiness check failed: " + e.getClass().getSimpleName());
      close();
      return false;
    }
  }

  public synchronized boolean ready(Instant now) {
    if (dynamic != null) {
      return dynamicReady(now);
    }
    if (Duration.between(checkedAt, now).compareTo(CACHE) < 0) {
      return lastResult;
    }
    boolean result;
    try {
      Connection c = connection(now);
      try (Statement st = c.createStatement()) {
        st.setQueryTimeout(LOGIN_TIMEOUT_SECONDS);
        result = st.execute("SELECT 1");
      }
    } catch (SQLException | RuntimeException e) {
      // The cause class only: driver messages can echo connection properties.
      System.err.println("database readiness check failed: " + e.getClass().getSimpleName());
      close();
      result = false;
    }
    lastResult = result;
    checkedAt = now;
    return result;
  }

  /** The reused connection, re-opened (fresh IAM token) when too old or no longer valid. */
  synchronized Connection connection(Instant now) throws SQLException {
    if (dynamic != null) {
      throw new IllegalStateException("Dynamic connections require a current snapshot");
    }
    boolean expired = Duration.between(openedAt, now).compareTo(MAX_LIFETIME) >= 0;
    if (current != null && (expired || !current.isValid(LOGIN_TIMEOUT_SECONDS))) {
      close();
    }
    if (current == null) {
      current = connector.connect();
      openedAt = now;
    }
    return current;
  }

  /** Closes the reused connection; safe to call more than once. */
  public synchronized void close() {
    try {
      disconnect();
    } catch (SQLException | RuntimeException e) {
      System.err.println("database close failed: " + e.getClass().getSimpleName());
    }
  }

  private void disconnect() throws SQLException {
    Connection previous = current;
    current = null;
    if (dynamic != null) {
      fingerprint = null;
      lastProbe = null;
      checkedAt = Instant.EPOCH;
      lastResult = false;
    }
    if (previous != null) {
      previous.close();
    }
  }
}
