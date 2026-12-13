package portfolio.sampleapi;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.time.Clock;
import java.util.Optional;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

/**
 * Sample API implementing the kubernetes/apps/sample-api container contract: port
 * 8080, /healthz/live, /healthz/ready, /metrics and a JSON root route. GET and HEAD
 * only; request bodies are never read.
 */
public final class App {

  static final int MAX_THREADS = 16;
  static final int SHUTDOWN_GRACE_SECONDS = 20;

  private final Config config;
  private final Optional<Database> database;
  private final Metrics metrics = new Metrics();
  private final Clock clock;
  private volatile boolean shuttingDown;

  App(Config config, Optional<Database> database, Clock clock) {
    this.config = config;
    this.database = database;
    this.clock = clock;
  }

  public static void main(String[] args) throws IOException {
    Config config = Config.fromEnvironment(System.getenv());
    Optional<Database> database = config.database().map(settings -> switch (settings.authMode()) {
      case IAM -> Database.iamAuthenticated(settings);
      case VAULT_DYNAMIC -> Database.vaultDynamicAuthenticated(settings);
    });
    App app = new App(config, database, Clock.systemUTC());
    app.start();
  }

  HttpServer start() throws IOException {
    HttpServer server = HttpServer.create(new InetSocketAddress(config.port()), 128);
    ExecutorService executor = Executors.newFixedThreadPool(MAX_THREADS);
    server.setExecutor(executor);
    server.createContext("/", this::handle);
    Runtime.getRuntime().addShutdownHook(new Thread(() -> {
      // SIGTERM: fail readiness first so the endpoint is removed, then drain. The
      // Pod's terminationGracePeriodSeconds (30) exceeds this grace.
      shuttingDown = true;
      server.stop(SHUTDOWN_GRACE_SECONDS);
      executor.shutdown();
      try {
        executor.awaitTermination(5, TimeUnit.SECONDS);
      } catch (InterruptedException e) {
        Thread.currentThread().interrupt();
      }
      database.ifPresent(Database::close);
    }));
    server.start();
    System.out.println("sample-api listening on port " + config.port());
    return server;
  }

  void handle(HttpExchange exchange) throws IOException {
    String route;
    int status;
    String body;
    String contentType = "application/json";
    String method = exchange.getRequestMethod();
    String path = exchange.getRequestURI().getPath();

    if (!"GET".equals(method) && !"HEAD".equals(method)) {
      route = "other";
      status = 405;
      body = "{\"error\":\"method not allowed\"}";
      exchange.getResponseHeaders().set("Allow", "GET, HEAD");
    } else {
      switch (path) {
        case "/healthz/live" -> {
          route = "live";
          status = 200;
          body = "{\"status\":\"live\"}";
        }
        case "/healthz/ready" -> {
          route = "ready";
          boolean ready = ready();
          status = ready ? 200 : 503;
          body = ready ? "{\"status\":\"ready\"}" : "{\"status\":\"not ready\"}";
        }
        case "/metrics" -> {
          route = "metrics";
          status = 200;
          body = metrics.render();
          contentType = "text/plain; version=0.0.4; charset=utf-8";
        }
        case "/" -> {
          route = "root";
          status = 200;
          body = "{\"service\":\"sample-api\",\"database\":\""
              + database.map(Database::authLabel).orElse("none") + "\"}";
        }
        default -> {
          route = "other";
          status = 404;
          body = "{\"error\":\"not found\"}";
        }
      }
    }
    metrics.recordRequest(route, status);
    byte[] bytes = body.getBytes(StandardCharsets.UTF_8);
    exchange.getResponseHeaders().set("Content-Type", contentType);
    exchange.getResponseHeaders().set("Cache-Control", "no-store");
    exchange.getResponseHeaders().set("X-Content-Type-Options", "nosniff");
    if ("HEAD".equals(method)) {
      exchange.sendResponseHeaders(status, -1);
      exchange.close();
      return;
    }
    exchange.sendResponseHeaders(status, bytes.length);
    try (OutputStream out = exchange.getResponseBody()) {
      out.write(bytes);
    }
  }

  boolean ready() {
    if (shuttingDown) {
      return false;
    }
    if (config.secretRequired() && !config.secretPresent()) {
      return false;
    }
    if (database.isPresent()) {
      boolean ok = database.get().ready(clock.instant());
      if (!ok) {
        metrics.recordDatabaseCheckFailure();
      }
      return ok;
    }
    return true;
  }
}
