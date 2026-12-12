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
 */
public final class Database {

  public record Settings(String host, int port, String name, String user, String region, Path sslRootCert) {}

  /** Seam for tests: produces a JDBC connection or throws. */
  @FunctionalInterface
  public interface Connector {
    Connection connect() throws SQLException;
  }

  static final Duration CACHE = Duration.ofSeconds(15);
  static final int LOGIN_TIMEOUT_SECONDS = 5;

  private final Connector connector;
  private volatile Instant checkedAt = Instant.EPOCH;
  private volatile boolean lastResult;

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

  public boolean ready(Instant now) {
    if (Duration.between(checkedAt, now).compareTo(CACHE) < 0) {
      return lastResult;
    }
    boolean result;
    try (Connection c = connector.connect(); Statement st = c.createStatement()) {
      st.setQueryTimeout(LOGIN_TIMEOUT_SECONDS);
      result = st.execute("SELECT 1");
    } catch (SQLException | RuntimeException e) {
      // The cause class only: driver messages can echo connection properties.
      System.err.println("database readiness check failed: " + e.getClass().getSimpleName());
      result = false;
    }
    lastResult = result;
    checkedAt = now;
    return result;
  }
}
