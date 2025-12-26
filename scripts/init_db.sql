-- Create database if not exists
CREATE DATABASE IF NOT EXISTS compliance_db;
USE compliance_db;

-- Documents table
CREATE TABLE IF NOT EXISTS documents (
    id VARCHAR(255) PRIMARY KEY,
    name VARCHAR(500) NOT NULL,
    file_type VARCHAR(50),
    gdrive_id VARCHAR(255) UNIQUE NOT NULL,
    file_path TEXT,
    content_hash VARCHAR(64),
    size_bytes BIGINT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    modified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    last_processed_at TIMESTAMP,
    version INT DEFAULT 1,
    status ENUM('pending', 'processing', 'completed', 'error') DEFAULT 'pending',
    INDEX idx_gdrive_id (gdrive_id),
    INDEX idx_modified_at (modified_at),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Document versions for history tracking
CREATE TABLE IF NOT EXISTS document_versions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    document_id VARCHAR(255) NOT NULL,
    version INT NOT NULL,
    content_hash VARCHAR(64),
    content_text LONGTEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
    INDEX idx_document_version (document_id, version)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Change detection logs
CREATE TABLE IF NOT EXISTS change_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    document_id VARCHAR(255) NOT NULL,
    change_type ENUM('created', 'modified', 'deleted', 'renamed') NOT NULL,
    old_version INT,
    new_version INT,
    change_summary TEXT,
    diff_text LONGTEXT,
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
    INDEX idx_document_id (document_id),
    INDEX idx_detected_at (detected_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Compliance impact analysis
CREATE TABLE IF NOT EXISTS compliance_impacts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    change_log_id INT NOT NULL,
    document_id VARCHAR(255) NOT NULL,
    impact_level ENUM('critical', 'high', 'medium', 'low', 'none') NOT NULL,
    affected_policies TEXT,
    affected_departments TEXT,
    compliance_areas TEXT,
    risk_assessment TEXT,
    recommended_actions LONGTEXT,
    stakeholders_to_notify TEXT,
    analysis_completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (change_log_id) REFERENCES change_logs(id) ON DELETE CASCADE,
    FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
    INDEX idx_impact_level (impact_level),
    INDEX idx_document_id (document_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Notifications sent
CREATE TABLE IF NOT EXISTS notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    compliance_impact_id INT NOT NULL,
    notification_type ENUM('email', 'slack', 'teams', 'webhook') NOT NULL,
    recipient VARCHAR(255) NOT NULL,
    subject VARCHAR(500),
    message LONGTEXT,
    status ENUM('pending', 'sent', 'failed') DEFAULT 'pending',
    sent_at TIMESTAMP NULL,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (compliance_impact_id) REFERENCES compliance_impacts(id) ON DELETE CASCADE,
    INDEX idx_status (status),
    INDEX idx_sent_at (sent_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Stakeholders
CREATE TABLE IF NOT EXISTS stakeholders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL,
    department VARCHAR(100),
    role VARCHAR(100),
    notification_preferences JSON,
    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_email (email),
    INDEX idx_department (department)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Policy rules for compliance checking
CREATE TABLE IF NOT EXISTS compliance_rules (
    id INT AUTO_INCREMENT PRIMARY KEY,
    rule_name VARCHAR(255) NOT NULL,
    rule_description TEXT,
    rule_pattern TEXT,
    severity ENUM('critical', 'high', 'medium', 'low') NOT NULL,
    active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_active (active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Insert default stakeholders
INSERT INTO stakeholders (name, email, department, role) VALUES
('Compliance Team', 'compliance@company.com', 'Legal', 'Compliance Officer'),
('Risk Management', 'risk@company.com', 'Risk', 'Risk Manager'),
('Policy Admin', 'policy-admin@company.com', 'Administration', 'Policy Administrator')
ON DUPLICATE KEY UPDATE name=name;

-- Insert default compliance rules
INSERT INTO compliance_rules (rule_name, rule_description, rule_pattern, severity) VALUES
('GDPR Data Protection', 'Monitor for changes in data protection policies', 'GDPR|data protection|personal data|privacy', 'critical'),
('Financial Regulations', 'Monitor for changes in financial compliance', 'SOX|financial reporting|audit|internal controls', 'critical'),
('Security Policies', 'Monitor for changes in security requirements', 'security|authentication|access control|encryption', 'high'),
('HR Policies', 'Monitor for changes in HR and employee policies', 'employee|workplace|conduct|harassment|discrimination', 'medium')
ON DUPLICATE KEY UPDATE rule_name=rule_name;