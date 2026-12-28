-- Connect to the provisioned database before running this schema.

CREATE TABLE IF NOT EXISTS menu_items (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  name VARCHAR(120) NOT NULL,
  description TEXT,
  price DECIMAL(10,2) NOT NULL,
  category VARCHAR(30) NOT NULL,
  image_url VARCHAR(500),
  badge VARCHAR(50),
  available BOOLEAN NOT NULL DEFAULT TRUE,
  is_special BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS reservations (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  customer_name VARCHAR(120) NOT NULL,
  email VARCHAR(255) NOT NULL,
  phone VARCHAR(30) NOT NULL,
  reservation_date DATE NOT NULL,
  time_slot VARCHAR(20) NOT NULL,
  guests INT NOT NULL,
  special_requests TEXT,
  status ENUM('Pending','Confirmed','Cancelled','Completed') NOT NULL DEFAULT 'Pending',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS restaurant_tables (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  table_name VARCHAR(30) NOT NULL,
  capacity INT NOT NULL,
  status ENUM('Available','Reserved','Occupied','Blocked') NOT NULL DEFAULT 'Available'
);

CREATE TABLE IF NOT EXISTS blocked_slots (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  blocked_date DATE NOT NULL,
  time_slot VARCHAR(20),
  reason VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS orders (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  customer_name VARCHAR(120) NOT NULL,
  customer_email VARCHAR(255) NOT NULL,
  customer_phone VARCHAR(30) NOT NULL,
  total_amount DECIMAL(10,2) NOT NULL,
  status ENUM('New','Preparing','Ready','Delivered','Picked up') NOT NULL DEFAULT 'New',
  payment_status ENUM('Pending','Paid','Failed','Refunded') NOT NULL DEFAULT 'Pending',
  razorpay_order_id VARCHAR(100) UNIQUE,
  payment_id VARCHAR(100) UNIQUE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS order_items (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  order_id BIGINT UNSIGNED NOT NULL,
  menu_item_id BIGINT UNSIGNED NOT NULL,
  quantity INT NOT NULL,
  unit_price DECIMAL(10,2) NOT NULL,
  FOREIGN KEY (order_id) REFERENCES orders(id),
  FOREIGN KEY (menu_item_id) REFERENCES menu_items(id)
);

CREATE TABLE IF NOT EXISTS messages (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  name VARCHAR(120) NOT NULL,
  email VARCHAR(255) NOT NULL,
  subject VARCHAR(255),
  message TEXT NOT NULL,
  status ENUM('Unread','Read','Replied') NOT NULL DEFAULT 'Unread',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS reviews (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  name VARCHAR(120) NOT NULL,
  rating TINYINT NOT NULL,
  comment TEXT NOT NULL,
  status ENUM('Pending','Approved','Hidden') NOT NULL DEFAULT 'Pending',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS gallery_items (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  image_url VARCHAR(500) NOT NULL,
  caption VARCHAR(255),
  sort_order INT NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS restaurant_settings (
  id TINYINT PRIMARY KEY DEFAULT 1,
  name VARCHAR(120) NOT NULL,
  phone VARCHAR(30),
  email VARCHAR(255),
  address VARCHAR(255),
  opening_hours VARCHAR(100),
  map_coordinates VARCHAR(100),
  promotion_text VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS otp_codes (
  id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
  email VARCHAR(255) NOT NULL,
  otp_hash CHAR(64) NOT NULL,
  expires_at DATETIME NOT NULL,
  used BOOLEAN NOT NULL DEFAULT FALSE,
  attempts INT NOT NULL DEFAULT 0,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY (email)
);
