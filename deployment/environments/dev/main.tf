module "apis" {
  source     = "../../terraform/apis"
  project_id = var.google_cloud_project
}

module "network" {
  source               = "../../terraform/network"
  project_id           = var.google_cloud_project
  region               = var.google_cloud_location
  app_env              = var.app_env
  enable_vpc_connector = var.enable_vpc_connector
  depends_on           = [module.apis]
}

module "storage" {
  source               = "../../terraform/storage"
  project_id           = var.google_cloud_project
  region               = var.google_cloud_location
  app_env              = var.app_env
  create_buckets       = var.create_storage_buckets
  data_bucket_name     = var.data_bucket_name
  artifact_bucket_name = var.artifact_bucket_name
  depends_on           = [module.apis]
}

module "pubsub" {
  source     = "../../terraform/pubsub"
  project_id = var.google_cloud_project
  app_env    = var.app_env
  depends_on = [module.apis]
}

module "bigquery" {
  source     = "../../terraform/bigquery"
  project_id = var.google_cloud_project
  region     = var.google_cloud_location
  app_env    = var.app_env
  depends_on = [module.apis]
}

module "secrets" {
  source                = "../../terraform/secrets"
  project_id            = var.google_cloud_project
  app_env               = var.app_env
  alpha_vantage_api_key = var.alpha_vantage_api_key
  depends_on            = [module.apis]
}

module "vertexai" {
  source     = "../../terraform/vertexai"
  project_id = var.google_cloud_project
  region     = var.google_cloud_location
  app_env    = var.app_env
  depends_on = [module.apis]
}

module "cloudrun" {
  source                 = "../../terraform/cloudrun"
  project_id             = var.google_cloud_project
  region                 = var.google_cloud_location
  app_env                = var.app_env
  service_name           = var.cloud_run_service_name
  enable_iap             = var.enable_iap
  iap_allowed_user_email = var.iap_allowed_user_email
  vpc_connector_id       = module.network.vpc_connector_id
  alpha_vantage_secret_id = module.secrets.alpha_vantage_secret_id
  data_bucket_name       = module.storage.data_bucket_name
  artifact_bucket_name   = module.storage.artifact_bucket_name
  depends_on             = [module.apis, module.storage, module.secrets]
}

module "monitoring" {
  source                  = "../../terraform/monitoring"
  project_id              = var.google_cloud_project
  app_env                 = var.app_env
  service_url             = module.cloudrun.service_url
  notification_channel_id = var.notification_channel_id
  depends_on              = [module.cloudrun]
}
