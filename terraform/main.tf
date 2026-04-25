# 1. Variable Declarations
variable "project_id" {
  type        = string
  description = "The GCP Project ID where resources will be deployed"
}

# 2. Provider Configuration
# Region is now explicitly set to europe-west1 to support Gemini models
provider "google" {
  project = var.project_id
  region  = "europe-west1"
}

# 3. Dataset Creation
# Moving the dataset to europe-west1 is required for model compatibility
resource "google_bigquery_dataset" "aiops_dataset" {
  dataset_id    = "log_anomaly_data"
  friendly_name = "AIOps Log Data"
  location      = "europe-west1"
  delete_contents_on_destroy = true 
}

# 4. BigQuery Connection
# This creates the service account identity for BigQuery to talk to Vertex AI
resource "google_bigquery_connection" "ai_connection" {
  connection_id = "ai-bridge"
  location      = "europe-west1"
  friendly_name = "Bridge for Vertex AI Embeddings"
  cloud_resource {}
}

# 5. IAM Permission
# Grants the connection's service account access to Vertex AI
resource "google_project_iam_member" "connection_ai_user" {
  project = var.project_id
  role    = "roles/aiplatform.user"
  # Notice the [0] added after cloud_resource
  member = "serviceAccount:${google_bigquery_connection.ai_connection.cloud_resource[0].service_account_id}"
}

# 6. Propagation Delay Handler
# Adds a 30-second pause to allow IAM permissions to sync across GCP
resource "time_sleep" "wait_30_seconds" {
  depends_on = [google_project_iam_member.connection_ai_user]
  create_duration = "30s"
}

# 7. Agent Knowledge Base Table
# Explicitly references the dataset to ensure correct creation order
resource "google_bigquery_table" "agent_knowledge_base" {
  dataset_id = google_bigquery_dataset.aiops_dataset.dataset_id
  table_id   = "agent_knowledge_base"

  schema = <<EOF
[
  {"name": "doc_category", "type": "STRING", "mode": "REQUIRED"},
  {"name": "content", "type": "STRING", "mode": "REQUIRED"},
  {"name": "embedding", "type": "FLOAT64", "mode": "REPEATED"}
]
EOF
}

# 8. Embedding Model Initialization Routine
# Stored procedure to create the remote model with the supported Gemini endpoint
resource "google_bigquery_routine" "create_embedding_model" {
  dataset_id      = google_bigquery_dataset.aiops_dataset.dataset_id
  routine_id      = "init_embedding_model"
  routine_type    = "PROCEDURE"
  language        = "SQL"
  
  definition_body = <<EOF
    CREATE OR REPLACE MODEL `${google_bigquery_dataset.aiops_dataset.dataset_id}.embedding_model`
    REMOTE WITH CONNECTION `europe-west1.ai-bridge`
    OPTIONS (ENDPOINT = 'gemini-embedding-001');
EOF

  depends_on = [time_sleep.wait_30_seconds]
}

# 9. Model Execution Trigger
# Calls the routine automatically after infrastructure is deployed
resource "null_resource" "execute_model_init" {
  provisioner "local-exec" {
    command = "bq query --project_id=${var.project_id} --use_legacy_sql=false 'CALL `${google_bigquery_dataset.aiops_dataset.dataset_id}.init_embedding_model`()'"
  }

  depends_on = [google_bigquery_routine.create_embedding_model]
}

# 10. The "Staging" bucket where Agent code and dependencies live
resource "google_storage_bucket" "agent_staging" {
  name          = "${var.project_id}-agent-staging"
  location      = "europe-west1"
  force_destroy = true
  uniform_bucket_level_access = true
}
