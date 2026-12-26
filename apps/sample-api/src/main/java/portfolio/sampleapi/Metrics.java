package portfolio.sampleapi;

import java.util.Map;
import java.util.TreeMap;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.LongAdder;

/**
 * Minimal Prometheus text exposition (format 0.0.4) with bounded label values: the
 * route label is one of a fixed set, so request paths never create new series.
 */
public final class Metrics {

  private final Map<String, LongAdder> requests = new ConcurrentHashMap<>();
  private final LongAdder databaseChecksFailed = new LongAdder();
  private final long startedEpochSeconds = System.currentTimeMillis() / 1000;

  public void recordRequest(String route, int status) {
    requests.computeIfAbsent(route + "|" + (status / 100) + "xx", k -> new LongAdder()).increment();
  }

  public void recordDatabaseCheckFailure() {
    databaseChecksFailed.increment();
  }

  public String render() {
    StringBuilder out = new StringBuilder();
    out.append("# HELP sample_api_requests_total HTTP requests by route and status class.\n");
    out.append("# TYPE sample_api_requests_total counter\n");
    Map<String, LongAdder> sorted = new TreeMap<>(requests);
    for (Map.Entry<String, LongAdder> e : sorted.entrySet()) {
      String[] parts = e.getKey().split("\\|", 2);
      out.append("sample_api_requests_total{route=\"").append(parts[0])
          .append("\",status=\"").append(parts[1]).append("\"} ")
          .append(e.getValue().sum()).append('\n');
    }
    out.append("# HELP sample_api_database_check_failures_total Failed readiness database checks.\n");
    out.append("# TYPE sample_api_database_check_failures_total counter\n");
    out.append("sample_api_database_check_failures_total ").append(databaseChecksFailed.sum()).append('\n');
    out.append("# HELP sample_api_start_time_seconds Process start time.\n");
    out.append("# TYPE sample_api_start_time_seconds gauge\n");
    out.append("sample_api_start_time_seconds ").append(startedEpochSeconds).append('\n');
    return out.toString();
  }
}
