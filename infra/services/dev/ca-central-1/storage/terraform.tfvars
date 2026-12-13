# Committed non-secret DEV values. Real values (account ID, key and role ARNs) belong
# only in the untracked local.auto.tfvars.
project        = "project"      # DUMMY / EXTERNAL INPUT: replace in untracked local.auto.tfvars
aws_account_id = "123456789012" # DUMMY / EXTERNAL INPUT: replace in untracked local.auto.tfvars
# Replace <account> and <id> in the examples below with the account and key IDs.

# Disabled until separately approved. Example shape (put real ARNs locally):
# s3_inventory = {
#   kms_key_arns = {
#     data     = "arn:aws:kms:ca-central-1:<account>:key/<id>"
#     audit    = "arn:aws:kms:ca-central-1:<account>:key/<id>"
#     artifact = "arn:aws:kms:ca-central-1:<account>:key/<id>"
#   }
#   trail_arns = ["arn:aws:cloudtrail:ca-central-1:<account>:trail/project-dev-trail-cloudtrail"]
#   access = {
#     data-raw = { writers = ["arn:aws:iam::<account>:role/project-dev-role-firehose"] }
#   }
# }
s3_inventory = null
