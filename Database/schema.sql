-- FreightX AI v2 | MySQL schema (generated from Backend/database.py).
-- Not required: `python -m Database.init_db` creates the same tables.
CREATE DATABASE IF NOT EXISTS freightx_ai_v2 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE freightx_ai_v2;

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(120) NOT NULL,
  email VARCHAR(190) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role VARCHAR(10) NOT NULL DEFAULT 'user',
  status VARCHAR(12) NOT NULL DEFAULT 'active',
  created_at DATETIME NOT NULL,
  last_login DATETIME NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS predictions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  public_id VARCHAR(24) NOT NULL UNIQUE,
  user_id INT NOT NULL,
  created_at DATETIME NOT NULL,
  origin VARCHAR(40) NOT NULL,
  destination VARCHAR(40) NOT NULL,
  cargo_type VARCHAR(40) NOT NULL,
  transport_mode VARCHAR(40) NOT NULL,
  tonnage DOUBLE NOT NULL,
  rate DOUBLE NOT NULL,
  total DOUBLE NOT NULL,
  latency_ms DOUBLE NULL,
  model_version VARCHAR(40) NULL,
  inputs_json LONGTEXT NOT NULL,
  result_json LONGTEXT NOT NULL,
  KEY idx_predictions_user_id (user_id),
  KEY idx_predictions_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS recommendations (
  id INT AUTO_INCREMENT PRIMARY KEY,
  prediction_id INT NOT NULL UNIQUE,
  user_id INT NOT NULL,
  created_at DATETIME NOT NULL,
  arm VARCHAR(30) NOT NULL,
  policy_version INT NOT NULL,
  propensity DOUBLE NOT NULL,
  explored TINYINT NOT NULL DEFAULT 0,
  recommended_vessel VARCHAR(30) NOT NULL,
  recommended_charter VARCHAR(30) NOT NULL,
  profile_source VARCHAR(10) NOT NULL DEFAULT 'policy',
  context_json LONGTEXT NOT NULL,
  options_json LONGTEXT NOT NULL,
  trace_json LONGTEXT NOT NULL,
  KEY idx_recommendations_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS feedback (
  id INT AUTO_INCREMENT PRIMARY KEY,
  recommendation_id INT NOT NULL UNIQUE,
  user_id INT NOT NULL,
  created_at DATETIME NOT NULL,
  used TINYINT NOT NULL,
  not_used_reason VARCHAR(255) NULL,
  satisfaction INT NULL,
  actual_cost_usd_per_tonne DOUBLE NULL,
  actual_transit_days DOUBLE NULL,
  was_delayed TINYINT NULL,
  actual_vessel VARCHAR(30) NULL,
  actual_charter VARCHAR(30) NULL,
  comments TEXT NULL,
  KEY idx_feedback_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS reward_records (
  id INT AUTO_INCREMENT PRIMARY KEY,
  feedback_id INT NOT NULL UNIQUE,
  recommendation_id INT NOT NULL,
  user_id INT NOT NULL,
  created_at DATETIME NOT NULL,
  arm VARCHAR(30) NOT NULL,
  reward DOUBLE NOT NULL,
  components_json TEXT NOT NULL,
  used_in_version INT NULL,
  KEY idx_reward_records_used_in_version (used_in_version)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS rl_policy_versions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  version INT NOT NULL UNIQUE,
  created_at DATETIME NOT NULL,
  status VARCHAR(12) NOT NULL,
  parent_version INT NULL,
  n_samples INT NOT NULL DEFAULT 0,
  params_json LONGTEXT NOT NULL,
  validation_json LONGTEXT NULL,
  note VARCHAR(255) NULL,
  triggered_by VARCHAR(190) NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS chat_messages (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  created_at DATETIME NOT NULL,
  role VARCHAR(10) NOT NULL,
  content LONGTEXT NOT NULL,
  sources_json TEXT NULL,
  grounded TINYINT NULL,
  llm_used TINYINT NULL,
  KEY idx_chat_messages_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS news_items (
  id INT AUTO_INCREMENT PRIMARY KEY,
  link_hash CHAR(40) NOT NULL UNIQUE,
  source VARCHAR(80) NOT NULL,
  title VARCHAR(500) NOT NULL,
  link VARCHAR(1000) NOT NULL,
  summary TEXT NULL,
  image_url VARCHAR(1000) NULL,
  category VARCHAR(30) NULL,
  published_at DATETIME NULL,
  fetched_at DATETIME NOT NULL,
  KEY idx_news_items_published_at (published_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS news_sources (
  name VARCHAR(80) NOT NULL PRIMARY KEY,
  url VARCHAR(500) NOT NULL,
  last_attempt_at DATETIME NULL,
  last_ok_at DATETIME NULL,
  last_error VARCHAR(300) NULL,
  item_count INT NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS audit_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  created_at DATETIME NOT NULL,
  type VARCHAR(30) NOT NULL,
  level VARCHAR(10) NOT NULL,
  user_email VARCHAR(190) NULL,
  message VARCHAR(500) NOT NULL,
  KEY idx_audit_logs_created_at (created_at),
  KEY idx_audit_logs_type (type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
