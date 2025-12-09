/*
 Navicat MySQL Data Transfer
 Project Name: Mock Proxy Platform
 Database Name: mock_db
 Target Server Type    : MySQL 8.0+
 Encoding              : 65001 (UTF-8)
 Description           : 集成流式支持与多租户隔离的最终版结构
*/

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- ----------------------------
-- 1. 创建数据库 (如果不存在)
-- ----------------------------
CREATE DATABASE IF NOT EXISTS `mock_db` CHARACTER SET 'utf8mb4' COLLATE 'utf8mb4_unicode_ci';
USE `mock_db`;

-- ----------------------------
-- 2. 删除旧表 (防止冲突，顺序很重要，先删子表)
-- ----------------------------
DROP TABLE IF EXISTS `mock_data`;
DROP TABLE IF EXISTS `interfaces`;
DROP TABLE IF EXISTS `projects`;
DROP TABLE IF EXISTS `users`;

-- ----------------------------
-- 3. 创建 Users 表
-- ----------------------------
CREATE TABLE `users` (
  `id` int NOT NULL AUTO_INCREMENT,
  `username` varchar(50) NOT NULL COMMENT '用户名',
  `hashed_password` varchar(255) NOT NULL COMMENT '加密后的密码',
  `email` varchar(100) DEFAULT NULL COMMENT '邮箱',
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `ix_users_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------
-- 4. 创建 Projects 表 (已修改：支持多租户前缀)
-- ----------------------------
CREATE TABLE `projects` (
  `id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL COMMENT '所属用户ID',
  `name` varchar(100) NOT NULL COMMENT '项目名称',
  `url_prefix` varchar(50) NOT NULL COMMENT '路由前缀',
  `proxy_target` varchar(255) DEFAULT NULL COMMENT '代理目标地址(兜底)',
  `description` varchar(255) DEFAULT NULL COMMENT '项目描述',
  PRIMARY KEY (`id`),
  -- 【关键修改】这里不再是全局唯一，而是 (用户ID + 前缀) 联合唯一
  -- 允许不同用户使用相同的 url_prefix (如 /mock/userA/mall 和 /mock/userB/mall)
  UNIQUE KEY `ix_user_prefix` (`user_id`, `url_prefix`),
  KEY `ix_projects_user_id` (`user_id`),
  CONSTRAINT `fk_projects_users` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------
-- 5. 创建 Interfaces 表
-- ----------------------------
CREATE TABLE `interfaces` (
  `id` int NOT NULL AUTO_INCREMENT,
  `project_id` int NOT NULL COMMENT '所属项目ID',
  `path` varchar(255) NOT NULL COMMENT '接口路径，如 /user/login',
  `method` varchar(10) NOT NULL DEFAULT 'GET' COMMENT 'HTTP方法: GET, POST...',
  `description` varchar(255) DEFAULT NULL COMMENT '接口描述',
  `is_mock_enabled` tinyint(1) DEFAULT '1' COMMENT '1=开启Mock拦截, 0=关闭(走代理)',
  `mock_strategy` varchar(20) DEFAULT 'selected' COMMENT 'Mock策略: selected, sequential',
  PRIMARY KEY (`id`),
  KEY `ix_interfaces_project_id` (`project_id`),
  CONSTRAINT `fk_interfaces_projects` FOREIGN KEY (`project_id`) REFERENCES `projects` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------
-- 6. 创建 Mock Data 表 (已修改：包含流式字段)
-- ----------------------------
CREATE TABLE `mock_data` (
  `id` int NOT NULL AUTO_INCREMENT,
  `interface_id` int NOT NULL COMMENT '所属接口ID',
  `name` varchar(100) NOT NULL COMMENT '场景名称，如: 登录成功',
  `response_body` json DEFAULT NULL COMMENT '返回的JSON数据(流式模式下应为数组)',
  `status_code` int DEFAULT '200' COMMENT 'HTTP状态码',
  `response_headers` json DEFAULT NULL COMMENT '自定义响应头',
  `sort_order` int DEFAULT '0' COMMENT '排序权重',
  `is_active` tinyint(1) DEFAULT '0' COMMENT '是否为当前激活使用的配置',
  `is_stream` tinyint(1) DEFAULT '0' COMMENT '是否开启流式返回(SSE)',
  `stream_delay` float DEFAULT '0.5' COMMENT '流式返回每段间隔秒数',
  PRIMARY KEY (`id`),
  KEY `ix_mock_data_interface_id` (`interface_id`),
  CONSTRAINT `fk_mock_data_interfaces` FOREIGN KEY (`interface_id`) REFERENCES `interfaces` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

SET FOREIGN_KEY_CHECKS = 1;

-- ----------------------------
-- 7. 初始化测试数据
-- ----------------------------
INSERT INTO `users` (`id`, `username`, `hashed_password`, `email`, `created_at`) 
VALUES (1, 'admin', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWJwF.kW9.8.E9/P2/gW8G6.B8f5uy', 'admin@example.com', NOW());