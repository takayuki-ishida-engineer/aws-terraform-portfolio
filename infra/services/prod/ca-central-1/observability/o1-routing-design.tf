# Calculation only: no module, data source, API or resource.
locals {
  o1_amp       = local.selection_bound && try(local.selection_functions.metrics_amp == true, false)
  o1_prom      = local.selection_bound && try(local.selection_functions.prometheus_collector == true, false)
  o1_adot      = local.selection_bound && try(local.selection_functions.adot == true, false)
  o1_scraper   = local.o1_prom ? "prometheus" : (local.o1_amp && local.o1_adot ? "adot" : null)
  o1_scrape_sa = local.o1_scraper == null ? null : "${var.scope.project}-${local.o1_scraper}"
  o1_classes   = var.o1_event_classes
}
variable "o1_event_classes" {
  type    = object({ lake = set(string), supplement = set(string), polling = set(string) })
  default = null
}
output "o1_routing_design" {
  value = {
    status                = local.selection_bound ? "DESIGN_ONLY" : "SELECTION_REQUIRED"
    scraper               = local.o1_scraper
    service_account       = local.o1_scrape_sa
    slo_days              = 28
    slo_target_percent    = 99.9
    metric_period_seconds = 300
    datapoints_to_alarm   = 2
    evaluation_periods    = 3
    missing_data          = "UNKNOWN"
    activation_permitted  = false
  }
  precondition {
    condition = local.o1_classes == null ? true : try(
      local.selection_bound && local.selection_v1.or["siem"] != "unselected" &&
      length(local.o1_classes.lake) > 0 &&
      alltrue([for id in setunion(local.o1_classes.lake, local.o1_classes.supplement, local.o1_classes.polling) :
      can(regex("^[a-z][a-z0-9_.-]{0,95}$", id))]) &&
      length(setintersection(local.o1_classes.lake, local.o1_classes.supplement)) == 0 &&
      length(setintersection(local.o1_classes.lake, local.o1_classes.polling)) == 0 &&
    length(setintersection(local.o1_classes.supplement, local.o1_classes.polling)) == 0, false)
    error_message = "Require a bound SIEM and one canonical producer for each event class."
  }
}
