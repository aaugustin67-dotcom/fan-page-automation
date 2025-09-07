#!/usr/bin/env python3
"""
Automation Orchestrator
Main system that coordinates all components of the fan page automation
"""

import os
import json
import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import sqlite3
from pathlib import Path
import schedule
import time
import threading

# Import our custom modules
from fan_account_manager import FanAccountManager
from social_media_poster import SocialMediaPoster
from optimal_scheduler import OptimalScheduler
from account_creator import AccountCreator

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AutomationOrchestrator:
    """Main orchestrator for the entire fan page automation system"""
    
    def __init__(self, config_file: str = "automation_config.json"):
        self.config_file = config_file
        self.config = self.load_config()
        
        # Initialize components
        self.account_manager = FanAccountManager()
        self.poster = SocialMediaPoster()
        self.scheduler = OptimalScheduler()
        self.account_creator = AccountCreator(headless=True)
        
        # System state
        self.is_running = False
        self.last_clip_check = None
        self.processing_queue = []
        
        # Initialize database
        self.init_orchestrator_database()
    
    def load_config(self) -> Dict:
        """Load configuration from file or create default"""
        default_config = {
            "clip_processing": {
                "enabled": True,
                "check_interval_minutes": 30,
                "max_clips_per_streamer": 50,
                "min_clip_duration": 15,
                "max_clip_duration": 60
            },
            "posting_schedule": {
                "enabled": True,
                "auto_schedule": True,
                "max_posts_per_day": {
                    "tiktok": 3,
                    "youtube": 2,
                    "instagram": 2
                }
            },
            "account_management": {
                "auto_create_accounts": False,
                "check_account_health": True,
                "health_check_interval_hours": 24
            },
            "content_filtering": {
                "enabled": True,
                "min_engagement_threshold": 100,
                "exclude_keywords": ["banned", "suspended", "copyright"],
                "require_keywords": ["clip", "highlight", "moment"]
            },
            "notifications": {
                "enabled": True,
                "email_alerts": False,
                "log_level": "INFO"
            }
        }
        
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    loaded_config = json.load(f)
                # Merge with defaults
                for key, value in default_config.items():
                    if key not in loaded_config:
                        loaded_config[key] = value
                return loaded_config
            except Exception as e:
                logger.error(f"Error loading config: {e}")
                return default_config
        else:
            # Save default config
            with open(self.config_file, 'w') as f:
                json.dump(default_config, f, indent=2)
            return default_config
    
    def save_config(self):
        """Save current configuration to file"""
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=2)
        logger.info("Configuration saved")
    
    def init_orchestrator_database(self):
        """Initialize orchestrator-specific database tables"""
        conn = sqlite3.connect(self.account_manager.database_path)
        cursor = conn.cursor()
        
        # Create system status table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS system_status (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                component TEXT NOT NULL,
                status TEXT NOT NULL,
                last_run TIMESTAMP,
                next_run TIMESTAMP,
                error_count INTEGER DEFAULT 0,
                last_error TEXT,
                created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create processing log table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS processing_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                streamer_name TEXT NOT NULL,
                action TEXT NOT NULL,
                status TEXT NOT NULL,
                details TEXT,
                processing_time_seconds REAL,
                created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info("Orchestrator database initialized")
    
    def update_system_status(self, component: str, status: str, next_run: datetime = None, error: str = None):
        """Update system component status"""
        conn = sqlite3.connect(self.account_manager.database_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO system_status 
            (component, status, last_run, next_run, error_count, last_error)
            VALUES (?, ?, ?, ?, 
                    COALESCE((SELECT error_count FROM system_status WHERE component = ?), 0) + ?,
                    ?)
        ''', (
            component, status, datetime.now(), next_run, 
            component, 1 if error else 0, error
        ))
        
        conn.commit()
        conn.close()
    
    def log_processing_action(self, streamer_name: str, action: str, status: str, 
                            details: str = None, processing_time: float = None):
        """Log processing action to database"""
        conn = sqlite3.connect(self.account_manager.database_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO processing_log 
            (streamer_name, action, status, details, processing_time_seconds)
            VALUES (?, ?, ?, ?, ?)
        ''', (streamer_name, action, status, details, processing_time))
        
        conn.commit()
        conn.close()
    
    def process_twitch_clips(self, streamer_name: str) -> List[Dict]:
        """Process Twitch clips for a specific streamer"""
        start_time = time.time()
        
        try:
            logger.info(f"Processing clips for {streamer_name}")
            
            # Import clip processing modules
            from twitch_clip_downloader import TwitchClipDownloader
            from clip_processing_pipeline import ClipProcessor
            
            downloader = TwitchClipDownloader()
            processor = ClipProcessor()
            
            # Get recent clips
            clips = downloader.get_top_clips(
                streamer_name, 
                limit=self.config['clip_processing']['max_clips_per_streamer'],
                period='week'
            )
            
            processed_clips = []
            
            for clip in clips:
                try:
                    # Download clip
                    video_path = downloader.download_clip(clip['url'], f"clips/{streamer_name}/")
                    
                    if video_path:
                        # Process clip
                        processed_clip = processor.process_clip(
                            video_path=video_path,
                            streamer_name=streamer_name,
                            clip_title=clip['title'],
                            clip_data=clip
                        )
                        
                        if processed_clip:
                            processed_clips.append(processed_clip)
                
                except Exception as e:
                    logger.error(f"Error processing clip {clip.get('id', 'unknown')}: {e}")
                    continue
            
            processing_time = time.time() - start_time
            
            self.log_processing_action(
                streamer_name, 
                'clip_processing', 
                'success',
                f"Processed {len(processed_clips)} clips",
                processing_time
            )
            
            logger.info(f"Successfully processed {len(processed_clips)} clips for {streamer_name}")
            return processed_clips
            
        except Exception as e:
            processing_time = time.time() - start_time
            error_msg = f"Error processing clips for {streamer_name}: {e}"
            logger.error(error_msg)
            
            self.log_processing_action(
                streamer_name,
                'clip_processing',
                'error',
                error_msg,
                processing_time
            )
            
            return []
    
    def schedule_processed_clips(self, processed_clips: List[Dict], streamer_name: str):
        """Schedule processed clips for posting"""
        try:
            logger.info(f"Scheduling {len(processed_clips)} clips for {streamer_name}")
            
            for clip in processed_clips:
                # Create posting workflow for each platform
                success = self.poster.create_posting_workflow(
                    streamer_name=streamer_name,
                    video_path=clip['processed_video_path'],
                    platforms=['youtube', 'tiktok', 'instagram']
                )
                
                if success:
                    logger.info(f"Scheduled clip: {clip['title']}")
                else:
                    logger.warning(f"Failed to schedule clip: {clip['title']}")
            
            self.log_processing_action(
                streamer_name,
                'clip_scheduling',
                'success',
                f"Scheduled {len(processed_clips)} clips"
            )
            
        except Exception as e:
            error_msg = f"Error scheduling clips for {streamer_name}: {e}"
            logger.error(error_msg)
            
            self.log_processing_action(
                streamer_name,
                'clip_scheduling',
                'error',
                error_msg
            )
    
    def process_posting_queue(self):
        """Process pending posts in the queue"""
        try:
            logger.info("Processing posting queue")
            
            results = self.poster.process_posting_queue(limit=20)
            
            self.update_system_status(
                'posting_queue',
                'success',
                datetime.now() + timedelta(hours=1)
            )
            
            logger.info(f"Queue processing results: {results}")
            
        except Exception as e:
            error_msg = f"Error processing posting queue: {e}"
            logger.error(error_msg)
            
            self.update_system_status(
                'posting_queue',
                'error',
                datetime.now() + timedelta(hours=1),
                error_msg
            )
    
    def check_account_health(self):
        """Check health of all fan accounts"""
        try:
            logger.info("Checking account health")
            
            all_accounts = self.account_manager.get_all_accounts()
            health_report = {}
            
            for streamer_name, accounts in all_accounts.items():
                health_report[streamer_name] = {}
                
                for platform, account_info in accounts.items():
                    # Basic health checks
                    is_healthy = True
                    issues = []
                    
                    if account_info['status'] != 'active':
                        is_healthy = False
                        issues.append(f"Account status: {account_info['status']}")
                    
                    if account_info['last_post_date']:
                        last_post = datetime.fromisoformat(account_info['last_post_date'])
                        days_since_post = (datetime.now() - last_post).days
                        
                        if days_since_post > 7:
                            is_healthy = False
                            issues.append(f"No posts in {days_since_post} days")
                    
                    health_report[streamer_name][platform] = {
                        'healthy': is_healthy,
                        'issues': issues,
                        'follower_count': account_info['follower_count'],
                        'post_count': account_info['post_count']
                    }
            
            self.update_system_status(
                'account_health',
                'success',
                datetime.now() + timedelta(hours=24)
            )
            
            # Log unhealthy accounts
            for streamer_name, accounts in health_report.items():
                for platform, health in accounts.items():
                    if not health['healthy']:
                        logger.warning(f"Account health issue - {streamer_name} on {platform}: {health['issues']}")
            
        except Exception as e:
            error_msg = f"Error checking account health: {e}"
            logger.error(error_msg)
            
            self.update_system_status(
                'account_health',
                'error',
                datetime.now() + timedelta(hours=24),
                error_msg
            )
    
    def run_daily_processing(self):
        """Run daily processing tasks"""
        logger.info("Starting daily processing")
        
        # Process clips for each streamer
        for streamer_name in self.account_manager.target_streamers.keys():
            if self.config['clip_processing']['enabled']:
                processed_clips = self.process_twitch_clips(streamer_name)
                
                if processed_clips:
                    self.schedule_processed_clips(processed_clips, streamer_name)
            
            # Add delay between streamers to be respectful
            time.sleep(60)
        
        logger.info("Daily processing completed")
    
    def run_hourly_processing(self):
        """Run hourly processing tasks"""
        logger.info("Starting hourly processing")
        
        # Process posting queue
        if self.config['posting_schedule']['enabled']:
            self.process_posting_queue()
        
        logger.info("Hourly processing completed")
    
    def setup_scheduling(self):
        """Setup automated scheduling"""
        # Daily tasks
        schedule.every().day.at("06:00").do(self.run_daily_processing)
        schedule.every().day.at("18:00").do(self.check_account_health)
        
        # Hourly tasks
        schedule.every().hour.do(self.run_hourly_processing)
        
        logger.info("Automated scheduling configured")
    
    def start_automation(self):
        """Start the automation system"""
        logger.info("Starting automation orchestrator")
        
        self.is_running = True
        self.setup_scheduling()
        
        # Update system status
        self.update_system_status('orchestrator', 'running')
        
        # Main loop
        while self.is_running:
            try:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
                
            except KeyboardInterrupt:
                logger.info("Received interrupt signal")
                break
            except Exception as e:
                logger.error(f"Error in main loop: {e}")
                time.sleep(300)  # Wait 5 minutes before retrying
        
        self.stop_automation()
    
    def stop_automation(self):
        """Stop the automation system"""
        logger.info("Stopping automation orchestrator")
        
        self.is_running = False
        
        # Cleanup components
        if self.poster:
            self.poster.cleanup()
        
        if self.account_creator:
            self.account_creator.cleanup()
        
        # Update system status
        self.update_system_status('orchestrator', 'stopped')
        
        logger.info("Automation orchestrator stopped")
    
    def get_system_status(self) -> Dict:
        """Get current system status"""
        conn = sqlite3.connect(self.account_manager.database_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT component, status, last_run, next_run, error_count, last_error
            FROM system_status
            ORDER BY component
        ''')
        
        results = cursor.fetchall()
        conn.close()
        
        status = {}
        for row in results:
            status[row[0]] = {
                'status': row[1],
                'last_run': row[2],
                'next_run': row[3],
                'error_count': row[4],
                'last_error': row[5]
            }
        
        return status
    
    def get_processing_stats(self, days_back: int = 7) -> Dict:
        """Get processing statistics"""
        conn = sqlite3.connect(self.account_manager.database_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT streamer_name, action, status, COUNT(*) as count,
                   AVG(processing_time_seconds) as avg_time
            FROM processing_log
            WHERE created_date >= DATE('now', '-{} days')
            GROUP BY streamer_name, action, status
            ORDER BY streamer_name, action
        '''.format(days_back))
        
        results = cursor.fetchall()
        conn.close()
        
        stats = {}
        for row in results:
            streamer = row[0]
            action = row[1]
            status = row[2]
            count = row[3]
            avg_time = row[4] or 0
            
            if streamer not in stats:
                stats[streamer] = {}
            
            if action not in stats[streamer]:
                stats[streamer][action] = {}
            
            stats[streamer][action][status] = {
                'count': count,
                'avg_processing_time': avg_time
            }
        
        return stats
    
    def generate_status_report(self) -> str:
        """Generate comprehensive status report"""
        report = "# Automation System Status Report\n\n"
        report += f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        
        # System status
        report += "## System Components\n\n"
        system_status = self.get_system_status()
        
        if system_status:
            report += "| Component | Status | Last Run | Next Run | Errors |\n"
            report += "|-----------|--------|----------|----------|--------|\n"
            
            for component, status in system_status.items():
                last_run = status['last_run'] or 'Never'
                next_run = status['next_run'] or 'Not scheduled'
                error_count = status['error_count'] or 0
                
                report += f"| {component} | {status['status']} | {last_run} | {next_run} | {error_count} |\n"
            
            report += "\n"
        
        # Processing statistics
        report += "## Processing Statistics (Last 7 Days)\n\n"
        processing_stats = self.get_processing_stats()
        
        for streamer_name, actions in processing_stats.items():
            report += f"### {streamer_name}\n\n"
            
            for action, statuses in actions.items():
                report += f"**{action.replace('_', ' ').title()}**:\n"
                
                for status, data in statuses.items():
                    avg_time = data['avg_processing_time']
                    report += f"- {status.title()}: {data['count']} operations"
                    
                    if avg_time > 0:
                        report += f" (avg: {avg_time:.1f}s)"
                    
                    report += "\n"
                
                report += "\n"
        
        # Account status
        report += "## Account Status\n\n"
        all_accounts = self.account_manager.get_all_accounts()
        
        for streamer_name, accounts in all_accounts.items():
            if accounts:
                report += f"### {streamer_name}\n\n"
                
                for platform, account_info in accounts.items():
                    report += f"**{platform.title()}**: "
                    report += f"@{account_info['username']} - "
                    report += f"{account_info['status']} - "
                    report += f"{account_info['follower_count']} followers - "
                    report += f"{account_info['post_count']} posts\n"
                
                report += "\n"
        
        # Configuration
        report += "## Current Configuration\n\n"
        report += f"- Clip processing: {'Enabled' if self.config['clip_processing']['enabled'] else 'Disabled'}\n"
        report += f"- Auto scheduling: {'Enabled' if self.config['posting_schedule']['auto_schedule'] else 'Disabled'}\n"
        report += f"- Account health checks: {'Enabled' if self.config['account_management']['check_account_health'] else 'Disabled'}\n"
        report += f"- Content filtering: {'Enabled' if self.config['content_filtering']['enabled'] else 'Disabled'}\n"
        
        return report

def main():
    """Main function for running the orchestrator"""
    orchestrator = AutomationOrchestrator()
    
    try:
        # Generate initial status report
        report = orchestrator.generate_status_report()
        with open('system_status_report.md', 'w') as f:
            f.write(report)
        
        print("System status report generated: system_status_report.md")
        print("Configuration file:", orchestrator.config_file)
        
        # Start automation (commented out for testing)
        # orchestrator.start_automation()
        
    except KeyboardInterrupt:
        print("\nShutting down...")
        orchestrator.stop_automation()
    except Exception as e:
        print(f"Error: {e}")
        orchestrator.stop_automation()

if __name__ == "__main__":
    main()

