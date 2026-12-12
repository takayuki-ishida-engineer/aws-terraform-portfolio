package portfolio.sampleapi;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import java.util.Optional;

/**
 * Non-secret runtime configuration from environment variables. Secret material is only
 * ever read as a file under {@code /mnt/secrets} (CSI mount) and never logged.
 */
public record Config(
    int port,
    Path secretFile,
    boolean secretRequired,
    Optional<Database.Settings> database) {

  static final int DEFAULT_PORT = 8080;

  public static Config fromEnvironment(Map<String, String> env) {
    int port = parsePort(env.getOrDefault("PORT", Integer.toString(DEFAULT_PORT)));
    Path secretFile = Path.of(env.getOrDefault("APP_SECRET_FILE", "/mnt/secrets/app-config"));
    boolean secretRequired = Boolean.parseBoolean(env.getOrDefault("APP_SECRET_REQUIRED", "true"));

    Optional<Database.Settings> database = Optional.empty();
    String host = env.get("DB_HOST");
    if (host != null && !host.isBlank()) {
      database = Optional.of(new Database.Settings(
          host,
          parsePort(env.getOrDefault("DB_PORT", "5432")),
          require(env, "DB_NAME"),
          require(env, "DB_USER"),
          require(env, "AWS_REGION"),
          Path.of(env.getOrDefault("DB_SSL_ROOT_CERT", "/opt/app/rds-ca/global-bundle.pem"))));
    }
    return new Config(port, secretFile, secretRequired, database);
  }

  static int parsePort(String value) {
    int port;
    try {
      port = Integer.parseInt(value.trim());
    } catch (NumberFormatException e) {
      throw new IllegalArgumentException("port must be an integer");
    }
    if (port < 1 || port > 65535) {
      throw new IllegalArgumentException("port must be between 1 and 65535");
    }
    return port;
  }

  private static String require(Map<String, String> env, String name) {
    String value = env.get(name);
    if (value == null || value.isBlank()) {
      throw new IllegalArgumentException(name + " is required when DB_HOST is set");
    }
    return value;
  }

  /** The secret is present when the mounted file is a readable, non-empty regular file. */
  public boolean secretPresent() {
    try {
      return Files.isRegularFile(secretFile) && Files.isReadable(secretFile) && Files.size(secretFile) > 0;
    } catch (java.io.IOException e) {
      return false;
    }
  }
}
