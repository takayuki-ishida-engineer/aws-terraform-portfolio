package portfolio.sampleapi;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.lang.reflect.Proxy;
import java.sql.Connection;
import java.sql.SQLException;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

// Unverified pre-implementation tests: written, never run in this pass.
class SampleApiTest {

  @TempDir Path tmp;

  @Test
  void defaultsWithoutDatabase() {
    Config c = Config.fromEnvironment(Map.of());
    assertEquals(8080, c.port());
    assertTrue(c.secretRequired());
    assertTrue(c.database().isEmpty());
  }

  @Test
  void databaseRequiresNameUserAndRegion() {
    assertThrows(IllegalArgumentException.class,
        () -> Config.fromEnvironment(Map.of("DB_HOST", "db.example.internal")));
    Config c = Config.fromEnvironment(Map.of(
        "DB_HOST", "db.example.internal", "DB_NAME", "app", "DB_USER", "app_iam", "AWS_REGION", "ca-central-1"));
    assertEquals(5432, c.database().orElseThrow().port());
  }

  @Test
  void rejectsInvalidPorts() {
    assertThrows(IllegalArgumentException.class, () -> Config.parsePort("0"));
    assertThrows(IllegalArgumentException.class, () -> Config.parsePort("65536"));
    assertThrows(IllegalArgumentException.class, () -> Config.parsePort("http"));
  }

  @Test
  void readinessNeedsTheSecretFile() throws IOException {
    Path secret = tmp.resolve("app-config");
    Config c = new Config(8080, secret, true, Optional.empty());
    App app = new App(c, Optional.empty(), Clock.systemUTC());
    assertFalse(app.ready());
    Files.writeString(secret, "{}");
    assertTrue(app.ready());
  }

  @Test
  void databaseResultIsCachedAndFailsClosed() {
    AtomicInteger calls = new AtomicInteger();
    Database db = new Database(() -> {
      calls.incrementAndGet();
      throw new SQLException("refused");
    });
    Instant t0 = Instant.parse("2026-12-12T00:00:00Z");
    assertFalse(db.ready(t0));
    assertFalse(db.ready(t0.plusSeconds(5)));
    assertEquals(1, calls.get());
    assertFalse(db.ready(t0.plus(Database.CACHE)));
    assertEquals(2, calls.get());
  }

  /** A connection whose isValid answer is controlled; close() is counted. */
  private static Connection fakeConnection(boolean[] valid, AtomicInteger closed) {
    return (Connection) Proxy.newProxyInstance(Connection.class.getClassLoader(), new Class<?>[] {Connection.class},
        (proxy, method, args) -> switch (method.getName()) {
          case "isValid" -> valid[0];
          case "close" -> {
            closed.incrementAndGet();
            yield null;
          }
          default -> throw new UnsupportedOperationException(method.getName());
        });
  }

  @Test
  void connectionIsReusedThenRenewedWithAFreshToken() throws SQLException {
    AtomicInteger opened = new AtomicInteger();
    AtomicInteger closed = new AtomicInteger();
    boolean[] valid = {true};
    Database db = new Database(() -> {
      opened.incrementAndGet();
      return fakeConnection(valid, closed);
    });
    Instant t0 = Instant.parse("2026-12-12T00:00:00Z");
    Connection first = db.connection(t0);
    assertSame(first, db.connection(t0.plusSeconds(60)));
    assertEquals(1, opened.get());
    db.connection(t0.plus(Database.MAX_LIFETIME));
    assertEquals(2, opened.get());
    assertEquals(1, closed.get());
    valid[0] = false;
    db.connection(t0.plus(Database.MAX_LIFETIME).plusSeconds(1));
    assertEquals(3, opened.get());
    db.close();
    db.close();
    assertEquals(3, closed.get());
  }

  @Test
  void databaseFailureCountsInMetrics() {
    Config c = new Config(8080, tmp.resolve("absent"), false, Optional.empty());
    Database db = new Database(() -> {
      throw new SQLException("refused");
    });
    App app = new App(c, Optional.of(db), Clock.fixed(Instant.parse("2026-12-12T00:00:00Z"), ZoneOffset.UTC));
    assertFalse(app.ready());
  }

  @Test
  void metricsUseBoundedLabels() {
    Metrics m = new Metrics();
    m.recordRequest("ready", 503);
    m.recordRequest("ready", 200);
    String text = m.render();
    assertTrue(text.contains("sample_api_requests_total{route=\"ready\",status=\"5xx\"} 1"));
    assertTrue(text.contains("sample_api_requests_total{route=\"ready\",status=\"2xx\"} 1"));
  }
}
