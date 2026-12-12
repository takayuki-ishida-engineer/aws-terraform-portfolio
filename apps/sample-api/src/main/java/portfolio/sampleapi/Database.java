package portfolio.sampleapi;

import java.nio.file.Path;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.sql.Statement;
import java.time.Duration;
import java.time.Instant;
import java.util.Properties;
import software.amazon.awssdk.auth.credentials.DefaultCredentialsProvider;
import software.amazon.awssdk.regions.Region;
import software.amazon.awssdk.services.rds.RdsUtilities;
import software.amazon.awssdk.services.rds.model.GenerateAuthenticationTokenRequest;

/**
 * IAM database authentication (database_access client TLS contract): a short-lived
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

  public record Settings(String host, int port, String name, String user, String region, Path sslRootCert) {}

  /** Seam for tests: produces a JDBC connection or throws. */
  @FunctionalInterface
  public interface Connector {
    Connection connect() throws SQLException;
  }

  static final Duration CACHE = Duration.ofSeconds(15);
  static final Duration MAX_LIFETIME = Duration.ofMinutes(10);
  static final int LOGIN_TIMEOUT_SECONDS = 5;

  private final Connector connector;
  private volatile Instant checkedAt = Instant.EPOCH;
  private volatile boolean lastResult;
  private Connection current;
  private Instant openedAt = Instant.EPOCH;

  public Database(Connector connector) {
    this.connector = connector;
  }

  public static Database iamAuthenticated(Settings s) {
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
      Properties props = new Properties();
      props.setProperty("user", s.user());
      props.setProperty("password", token);
      props.setProperty("ssl", "true");
      props.setProperty("sslmode", "verify-full");
      props.setProperty("sslrootcert", s.sslRootCert().toString());
      props.setProperty("loginTimeout", Integer.toString(LOGIN_TIMEOUT_SECONDS));
      props.setProperty("connectTimeout", Integer.toString(LOGIN_TIMEOUT_SECONDS));
      props.setProperty("socketTimeout", "10");
      props.setProperty("ApplicationName", "sample-api");
      String url = "jdbc:postgresql://" + s.host() + ":" + s.port() + "/" + s.name();
      return DriverManager.getConnection(url, props);
    });
  }

  public synchronized boolean ready(Instant now) {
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
    if (current != null) {
      try {
        current.close();
      } catch (SQLException e) {
        System.err.println("database close failed: " + e.getClass().getSimpleName());
      }
      current = null;
    }
  }
}
