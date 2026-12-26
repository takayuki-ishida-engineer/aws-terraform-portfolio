package portfolio.sampleapi;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import java.util.Optional;

/**
 * Non-secret runtime configuration from environment variables. Secret material is only
 * read from mounted files and never logged.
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
    if (env.containsKey("DB_PASSWORD") || env.containsKey("PGPASSWORD")) {
      throw new IllegalArgumentException("Database password environment variables are forbidden");
    }
    if (host == null || host.isBlank()) {
      if (env.containsKey("DB_AUTH_MODE") || env.containsKey("DB_USER")
          || env.containsKey("DB_CREDENTIAL_DIR")) {
        throw new IllegalArgumentException("Database authentication requires DB_HOST");
      }
    } else {
      String mode = env.getOrDefault("DB_AUTH_MODE", "iam");
      Database.AuthMode authMode;
      String user = null;
      String region = null;
      Path directory = null;
      if ("iam".equals(mode)) {
        authMode = Database.AuthMode.IAM;
        if (env.containsKey("DB_CREDENTIAL_DIR")) {
          throw new IllegalArgumentException("IAM does not accept a credential directory");
        }
        user = require(env, "DB_USER");
        region = require(env, "AWS_REGION");
      } else if ("vault_dynamic".equals(mode)) {
        authMode = Database.AuthMode.VAULT_DYNAMIC;
        if (env.containsKey("DB_USER")
            || !Database.CREDENTIAL_DIR.toString().equals(env.get("DB_CREDENTIAL_DIR"))) {
          throw new IllegalArgumentException("Invalid dynamic database configuration");
        }
        directory = Database.CREDENTIAL_DIR;
      } else {
        throw new IllegalArgumentException("Invalid DB_AUTH_MODE");
      }
      database = Optional.of(new Database.Settings(
          host,
          parsePort(env.getOrDefault("DB_PORT", "5432")),
          require(env, "DB_NAME"),
          user,
          region,
          Path.of(env.getOrDefault("DB_SSL_ROOT_CERT", "/opt/app/rds-ca/global-bundle.pem")),
          authMode,
          directory));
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
