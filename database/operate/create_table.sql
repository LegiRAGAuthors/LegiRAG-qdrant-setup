-- 创建数据库（如果不存在）
CREATE DATABASE IF NOT EXISTS doc_templates
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_general_ci;

-- 使用这个数据库
USE doc_templates;

-- 创建文书模板表
CREATE TABLE IF NOT EXISTS document_templates (
    id INT AUTO_INCREMENT PRIMARY KEY,
    template_name VARCHAR(255) NOT NULL,   -- 模板名称
    content_text LONGTEXT,                 -- 提取的纯文本内容（用于搜索）
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP  -- 创建时间
); 