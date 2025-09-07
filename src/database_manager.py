#!/usr/bin/env python3
"""
Database Manager
Handles database connections with proper locking and connection pooling
"""

import sqlite3
import threading
import time
import logging
from contextlib import contextmanager
from typing import Dict, List, Optional, Any
import os

logger = logging.getLogger(__name__)

class DatabaseManager:
    """Thread-safe database manager with connection pooling"""
    
    def __init__(self, database_path: str = "fan_accounts.db"):
        self.database_path = database_path
        self.lock = threading.RLock()
        self.init_database()
    
    @contextmanager
    def get_connection(self):
        """Get a database connection with proper locking"""
        with self.lock:
            conn = None
            try:
                conn = sqlite3.connect(
                    self.database_path, 
                    timeout=30.0,  # 30 second timeout
                    check_same_thread=False
                )
                conn.row_factory = sqlite3.Row  # Enable dict-like access
                conn.execute("PRAGMA journal_mode=WAL")  # Enable WAL mode for better concurrency
                conn.execute("PRAGMA synchronous=NORMAL")  # Balance between safety and performance
                conn.execute("PRAGMA temp_store=memory")  # Use memory for temp storage
                conn.execute("PRAGMA mmap_size=268435456")  # 256MB mmap
                yield conn
            except sqlite3.OperationalError as e:
                if "database is locked" in str(e):
                    logger.warning("Database locked, retrying...")
                    time.sleep(0.1)
                    # Retry once
                    try:
                        if conn:
                            conn.close()
                        conn = sqlite3.connect(
                            self.database_path, 
                            timeout=30.0,
                            check_same_thread=False
                        )
                        conn.row_factory = sqlite3.Row
                        yield conn
                    except Exception as retry_e:
                        logger.error(f"Database retry failed: {retry_e}")
                        raise
                else:
                    logger.error(f"Database error: {e}")
                    raise
            finally:
                if conn:
                    conn.close()
    
    def init_database(self):
        """Initialize the database with all required tables"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Create accounts table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS fan_accounts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    streamer_name TEXT NOT NULL,
                    username_base TEXT NOT NULL,
                    platform TEXT NOT NULL,
                    username TEXT NOT NULL,
                    email TEXT,
                    phone TEXT,
                    password_hash TEXT,
                    account_id TEXT,
                    access_token TEXT,
                    refresh_token TEXT,
                    status TEXT DEFAULT 'pending',
                    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_post_date TIMESTAMP,
                    follower_count INTEGER DEFAULT 0,
                    post_count INTEGER DEFAULT 0,
                    notes TEXT,
                    UNIQUE(streamer_name, platform, username)
                )
            ''')
            
            # Create posting queue table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS posting_queue (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    account_id INTEGER,
                    streamer_name TEXT NOT NULL,
                    video_path TEXT NOT NULL,
                    title TEXT,
                    description TEXT,
                    hashtags TEXT,
                    scheduled_time TIMESTAMP,
                    platform TEXT NOT NULL,
                    status TEXT DEFAULT 'pending',
                    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    posted_date TIMESTAMP,
                    post_url TEXT,
                    engagement_data TEXT,
                    FOREIGN KEY (account_id) REFERENCES fan_accounts (id)
                )
            ''')
            
            # Create system config table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS system_config (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT UNIQUE NOT NULL,
                    value TEXT,
                    updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
            logger.info("Database initialized successfully")
    
    def save_account(self, streamer_name: str, platform: str, account_data: Dict) -> bool:
        """Save account information to database"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT OR REPLACE INTO fan_accounts 
                    (streamer_name, platform, username, status, follower_count, post_count, last_post_date, username_base)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    streamer_name,
                    platform,
                    account_data.get('username', ''),
                    account_data.get('status', 'active'),
                    account_data.get('follower_count', 0),
                    account_data.get('post_count', 0),
                    account_data.get('last_post_date'),
                    account_data.get('username', '')  # Use username as base for now
                ))
                
                conn.commit()
                logger.info(f"Saved account {account_data.get('username')} for {streamer_name} on {platform}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to save account: {e}")
            return False
    
    def get_all_accounts(self) -> Dict:
        """Get all accounts organized by streamer and platform"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT streamer_name, platform, username, status, follower_count, post_count, last_post_date
                    FROM fan_accounts
                    ORDER BY streamer_name, platform
                ''')
                
                accounts = {}
                for row in cursor.fetchall():
                    streamer = row['streamer_name']
                    platform = row['platform']
                    
                    if streamer not in accounts:
                        accounts[streamer] = {}
                    
                    accounts[streamer][platform] = {
                        'username': row['username'],
                        'status': row['status'],
                        'follower_count': row['follower_count'],
                        'post_count': row['post_count'],
                        'last_post_date': row['last_post_date']
                    }
                
                return accounts
                
        except Exception as e:
            logger.error(f"Failed to get accounts: {e}")
            return {}
    
    def get_accounts_by_streamer(self, streamer_name: str) -> Dict:
        """Get accounts for a specific streamer"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT platform, username, status, follower_count, post_count, last_post_date
                    FROM fan_accounts
                    WHERE streamer_name = ?
                    ORDER BY platform
                ''', (streamer_name,))
                
                accounts = {}
                for row in cursor.fetchall():
                    platform = row['platform']
                    accounts[platform] = {
                        'username': row['username'],
                        'status': row['status'],
                        'follower_count': row['follower_count'],
                        'post_count': row['post_count'],
                        'last_post_date': row['last_post_date']
                    }
                
                return accounts
                
        except Exception as e:
            logger.error(f"Failed to get accounts for {streamer_name}: {e}")
            return {}
    
    def add_to_posting_queue(self, streamer_name: str, platform: str, video_path: str, 
                           title: str, description: str, hashtags: List[str] = None, 
                           scheduled_time: str = None) -> bool:
        """Add content to posting queue"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                hashtags_str = ','.join(hashtags) if hashtags else ''
                
                cursor.execute('''
                    INSERT INTO posting_queue 
                    (streamer_name, platform, video_path, title, description, hashtags, scheduled_time)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    streamer_name,
                    platform,
                    video_path,
                    title,
                    description,
                    hashtags_str,
                    scheduled_time
                ))
                
                conn.commit()
                logger.info(f"Added to posting queue: {title} for {streamer_name} on {platform}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to add to posting queue: {e}")
            return False
    
    def get_posting_queue(self, platform: str = None, limit: int = 50) -> List[Dict]:
        """Get posting queue items"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                if platform:
                    cursor.execute('''
                        SELECT * FROM posting_queue 
                        WHERE platform = ? AND status = 'pending'
                        ORDER BY scheduled_time ASC, created_date ASC
                        LIMIT ?
                    ''', (platform, limit))
                else:
                    cursor.execute('''
                        SELECT * FROM posting_queue 
                        WHERE status = 'pending'
                        ORDER BY scheduled_time ASC, created_date ASC
                        LIMIT ?
                    ''', (limit,))
                
                queue = []
                for row in cursor.fetchall():
                    queue.append({
                        'id': row['id'],
                        'streamer_name': row['streamer_name'],
                        'platform': row['platform'],
                        'video_path': row['video_path'],
                        'title': row['title'],
                        'description': row['description'],
                        'hashtags': row['hashtags'].split(',') if row['hashtags'] else [],
                        'scheduled_time': row['scheduled_time'],
                        'status': row['status'],
                        'created_date': row['created_date']
                    })
                
                return queue
                
        except Exception as e:
            logger.error(f"Failed to get posting queue: {e}")
            return []
    
    def update_queue_item_status(self, item_id: int, status: str, post_url: str = None) -> bool:
        """Update the status of a queue item"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                if post_url:
                    cursor.execute('''
                        UPDATE posting_queue 
                        SET status = ?, post_url = ?, posted_date = CURRENT_TIMESTAMP
                        WHERE id = ?
                    ''', (status, post_url, item_id))
                else:
                    cursor.execute('''
                        UPDATE posting_queue 
                        SET status = ?
                        WHERE id = ?
                    ''', (status, item_id))
                
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"Failed to update queue item status: {e}")
            return False
    
    def get_config(self, key: str, default_value: str = None) -> str:
        """Get configuration value"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('SELECT value FROM system_config WHERE key = ?', (key,))
                row = cursor.fetchone()
                
                return row['value'] if row else default_value
                
        except Exception as e:
            logger.error(f"Failed to get config {key}: {e}")
            return default_value
    
    def set_config(self, key: str, value: str) -> bool:
        """Set configuration value"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT OR REPLACE INTO system_config (key, value, updated_date)
                    VALUES (?, ?, CURRENT_TIMESTAMP)
                ''', (key, value))
                
                conn.commit()
                return True
                
        except Exception as e:
            logger.error(f"Failed to set config {key}: {e}")
            return False

# Global database instance
db_manager = DatabaseManager()

