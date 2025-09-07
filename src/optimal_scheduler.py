#!/usr/bin/env python3
"""
Optimal Posting Scheduler
Analyzes and schedules posts at optimal times for maximum engagement
"""

import os
import json
import sqlite3
import logging
from datetime import datetime, timedelta, time
from typing import Dict, List, Optional, Tuple
import pytz
from dataclasses import dataclass
import random
import math

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class PostingWindow:
    """Represents an optimal posting time window"""
    platform: str
    day_of_week: int  # 0=Monday, 6=Sunday
    start_hour: int
    end_hour: int
    engagement_score: float
    timezone: str

@dataclass
class ScheduledPost:
    """Represents a scheduled post"""
    post_id: int
    streamer_name: str
    platform: str
    video_path: str
    title: str
    description: str
    hashtags: List[str]
    scheduled_time: datetime
    priority: int  # 1=high, 2=medium, 3=low

class OptimalScheduler:
    """Manages optimal posting schedules across platforms"""
    
    def __init__(self, database_path: str = "fan_accounts.db"):
        self.database_path = database_path
        self.init_scheduler_database()
        
        # Platform-specific optimal posting data (based on research)
        self.optimal_posting_windows = {
            'tiktok': [
                PostingWindow('tiktok', 1, 6, 10, 0.9, 'US/Eastern'),  # Tuesday 6-10 AM
                PostingWindow('tiktok', 1, 19, 21, 0.95, 'US/Eastern'), # Tuesday 7-9 PM
                PostingWindow('tiktok', 2, 6, 10, 0.85, 'US/Eastern'),  # Wednesday 6-10 AM
                PostingWindow('tiktok', 2, 19, 21, 0.9, 'US/Eastern'),  # Wednesday 7-9 PM
                PostingWindow('tiktok', 3, 7, 9, 0.8, 'US/Eastern'),    # Thursday 7-9 AM
                PostingWindow('tiktok', 3, 19, 21, 0.85, 'US/Eastern'), # Thursday 7-9 PM
                PostingWindow('tiktok', 4, 9, 12, 0.75, 'US/Eastern'),  # Friday 9 AM-12 PM
                PostingWindow('tiktok', 5, 12, 15, 0.8, 'US/Eastern'),  # Saturday 12-3 PM
                PostingWindow('tiktok', 6, 12, 15, 0.85, 'US/Eastern'), # Sunday 12-3 PM
            ],
            'youtube': [
                PostingWindow('youtube', 1, 14, 16, 0.9, 'US/Eastern'), # Tuesday 2-4 PM
                PostingWindow('youtube', 2, 14, 16, 0.95, 'US/Eastern'), # Wednesday 2-4 PM
                PostingWindow('youtube', 3, 14, 16, 0.9, 'US/Eastern'), # Thursday 2-4 PM
                PostingWindow('youtube', 4, 12, 15, 0.85, 'US/Eastern'), # Friday 12-3 PM
                PostingWindow('youtube', 5, 9, 11, 0.8, 'US/Eastern'),  # Saturday 9-11 AM
                PostingWindow('youtube', 6, 14, 17, 0.85, 'US/Eastern'), # Sunday 2-5 PM
                PostingWindow('youtube', 0, 14, 16, 0.75, 'US/Eastern'), # Monday 2-4 PM
            ],
            'instagram': [
                PostingWindow('instagram', 1, 11, 13, 0.9, 'US/Eastern'), # Tuesday 11 AM-1 PM
                PostingWindow('instagram', 2, 11, 13, 0.95, 'US/Eastern'), # Wednesday 11 AM-1 PM
                PostingWindow('instagram', 3, 11, 13, 0.9, 'US/Eastern'), # Thursday 11 AM-1 PM
                PostingWindow('instagram', 4, 11, 13, 0.85, 'US/Eastern'), # Friday 11 AM-1 PM
                PostingWindow('instagram', 5, 10, 12, 0.8, 'US/Eastern'),  # Saturday 10 AM-12 PM
                PostingWindow('instagram', 6, 12, 14, 0.85, 'US/Eastern'), # Sunday 12-2 PM
                PostingWindow('instagram', 0, 11, 13, 0.75, 'US/Eastern'), # Monday 11 AM-1 PM
            ]
        }
        
        # Posting frequency limits (posts per day)
        self.posting_limits = {
            'tiktok': {'min': 1, 'max': 4, 'optimal': 2},
            'youtube': {'min': 1, 'max': 3, 'optimal': 1},
            'instagram': {'min': 1, 'max': 3, 'optimal': 2}
        }
        
        # Content spacing (minimum hours between posts)
        self.content_spacing = {
            'tiktok': 4,    # 4 hours minimum
            'youtube': 8,   # 8 hours minimum
            'instagram': 6  # 6 hours minimum
        }
    
    def init_scheduler_database(self):
        """Initialize scheduler-specific database tables"""
        conn = sqlite3.connect(self.database_path)
        cursor = conn.cursor()
        
        # Create scheduling analytics table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS posting_analytics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                platform TEXT NOT NULL,
                streamer_name TEXT NOT NULL,
                post_time TIMESTAMP NOT NULL,
                day_of_week INTEGER NOT NULL,
                hour_of_day INTEGER NOT NULL,
                engagement_rate REAL,
                views INTEGER,
                likes INTEGER,
                comments INTEGER,
                shares INTEGER,
                created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create optimal windows table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS optimal_windows (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                platform TEXT NOT NULL,
                streamer_name TEXT,
                day_of_week INTEGER NOT NULL,
                start_hour INTEGER NOT NULL,
                end_hour INTEGER NOT NULL,
                engagement_score REAL NOT NULL,
                timezone TEXT DEFAULT 'US/Eastern',
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(platform, streamer_name, day_of_week, start_hour)
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info("Scheduler database initialized")
    
    def populate_default_windows(self):
        """Populate database with default optimal posting windows"""
        conn = sqlite3.connect(self.database_path)
        cursor = conn.cursor()
        
        for platform, windows in self.optimal_posting_windows.items():
            for window in windows:
                cursor.execute('''
                    INSERT OR REPLACE INTO optimal_windows 
                    (platform, day_of_week, start_hour, end_hour, engagement_score, timezone)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    window.platform,
                    window.day_of_week,
                    window.start_hour,
                    window.end_hour,
                    window.engagement_score,
                    window.timezone
                ))
        
        conn.commit()
        conn.close()
        logger.info("Default optimal windows populated")
    
    def get_optimal_posting_time(self, platform: str, target_date: datetime = None,
                                streamer_name: str = None) -> Optional[datetime]:
        """Find the next optimal posting time for a platform"""
        if target_date is None:
            target_date = datetime.now()
        
        # Get optimal windows for platform
        windows = self.get_platform_windows(platform, streamer_name)
        if not windows:
            logger.warning(f"No optimal windows found for {platform}")
            return None
        
        # Find the best window in the next 7 days
        best_time = None
        best_score = 0
        
        for days_ahead in range(7):
            check_date = target_date + timedelta(days=days_ahead)
            day_of_week = check_date.weekday()
            
            for window in windows:
                if window.day_of_week == day_of_week:
                    # Check if this time slot is available
                    optimal_hour = random.randint(window.start_hour, window.end_hour - 1)
                    optimal_minute = random.randint(0, 59)
                    
                    potential_time = check_date.replace(
                        hour=optimal_hour, 
                        minute=optimal_minute, 
                        second=0, 
                        microsecond=0
                    )
                    
                    # Check if this time conflicts with existing posts
                    if not self.has_posting_conflict(platform, potential_time, streamer_name):
                        if window.engagement_score > best_score:
                            best_time = potential_time
                            best_score = window.engagement_score
        
        return best_time
    
    def get_platform_windows(self, platform: str, streamer_name: str = None) -> List[PostingWindow]:
        """Get optimal posting windows for a platform"""
        conn = sqlite3.connect(self.database_path)
        cursor = conn.cursor()
        
        query = '''
            SELECT platform, day_of_week, start_hour, end_hour, engagement_score, timezone
            FROM optimal_windows 
            WHERE platform = ?
        '''
        params = [platform]
        
        if streamer_name:
            query += ' AND (streamer_name = ? OR streamer_name IS NULL)'
            params.append(streamer_name)
        
        query += ' ORDER BY engagement_score DESC'
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        conn.close()
        
        windows = []
        for row in results:
            windows.append(PostingWindow(
                platform=row[0],
                day_of_week=row[1],
                start_hour=row[2],
                end_hour=row[3],
                engagement_score=row[4],
                timezone=row[5] or 'US/Eastern'
            ))
        
        return windows
    
    def has_posting_conflict(self, platform: str, target_time: datetime, 
                           streamer_name: str = None) -> bool:
        """Check if posting at target time would conflict with existing posts"""
        conn = sqlite3.connect(self.database_path)
        cursor = conn.cursor()
        
        # Get minimum spacing for platform
        min_spacing = self.content_spacing.get(platform, 4)
        
        # Check for posts within the spacing window
        start_time = target_time - timedelta(hours=min_spacing)
        end_time = target_time + timedelta(hours=min_spacing)
        
        query = '''
            SELECT COUNT(*) FROM posting_queue pq
            JOIN fan_accounts fa ON pq.account_id = fa.id
            WHERE fa.platform = ? 
            AND pq.scheduled_time BETWEEN ? AND ?
            AND pq.status IN ('pending', 'posted')
        '''
        params = [platform, start_time, end_time]
        
        if streamer_name:
            query += ' AND fa.streamer_name = ?'
            params.append(streamer_name)
        
        cursor.execute(query, params)
        conflict_count = cursor.fetchone()[0]
        conn.close()
        
        return conflict_count > 0
    
    def schedule_content_batch(self, content_items: List[Dict], 
                              start_date: datetime = None) -> List[ScheduledPost]:
        """Schedule a batch of content across platforms optimally"""
        if start_date is None:
            start_date = datetime.now()
        
        scheduled_posts = []
        
        # Group content by streamer and platform
        content_groups = {}
        for item in content_items:
            key = (item['streamer_name'], item['platform'])
            if key not in content_groups:
                content_groups[key] = []
            content_groups[key].append(item)
        
        # Schedule each group
        for (streamer_name, platform), items in content_groups.items():
            current_date = start_date
            
            for item in items:
                optimal_time = self.get_optimal_posting_time(
                    platform, current_date, streamer_name
                )
                
                if optimal_time:
                    scheduled_post = ScheduledPost(
                        post_id=item.get('id', 0),
                        streamer_name=streamer_name,
                        platform=platform,
                        video_path=item['video_path'],
                        title=item['title'],
                        description=item['description'],
                        hashtags=item.get('hashtags', []),
                        scheduled_time=optimal_time,
                        priority=item.get('priority', 2)
                    )
                    
                    scheduled_posts.append(scheduled_post)
                    
                    # Update current_date to avoid conflicts
                    min_spacing = self.content_spacing.get(platform, 4)
                    current_date = optimal_time + timedelta(hours=min_spacing)
                else:
                    logger.warning(f"Could not find optimal time for {streamer_name} on {platform}")
        
        return scheduled_posts
    
    def create_posting_calendar(self, days_ahead: int = 30) -> Dict[str, List[Dict]]:
        """Create a comprehensive posting calendar"""
        calendar = {}
        start_date = datetime.now()
        
        for day in range(days_ahead):
            current_date = start_date + timedelta(days=day)
            date_key = current_date.strftime('%Y-%m-%d')
            calendar[date_key] = []
            
            # Get scheduled posts for this day
            conn = sqlite3.connect(self.database_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT pq.id, fa.streamer_name, fa.platform, fa.username,
                       pq.title, pq.scheduled_time, pq.status
                FROM posting_queue pq
                JOIN fan_accounts fa ON pq.account_id = fa.id
                WHERE DATE(pq.scheduled_time) = DATE(?)
                ORDER BY pq.scheduled_time
            ''', (current_date,))
            
            results = cursor.fetchall()
            conn.close()
            
            for row in results:
                calendar[date_key].append({
                    'id': row[0],
                    'streamer_name': row[1],
                    'platform': row[2],
                    'username': row[3],
                    'title': row[4],
                    'scheduled_time': row[5],
                    'status': row[6]
                })
        
        return calendar
    
    def analyze_posting_performance(self, days_back: int = 30) -> Dict[str, Dict]:
        """Analyze posting performance to optimize future scheduling"""
        conn = sqlite3.connect(self.database_path)
        cursor = conn.cursor()
        
        # Get performance data
        cursor.execute('''
            SELECT platform, day_of_week, hour_of_day,
                   AVG(engagement_rate) as avg_engagement,
                   AVG(views) as avg_views,
                   COUNT(*) as post_count
            FROM posting_analytics
            WHERE created_date >= DATE('now', '-{} days')
            GROUP BY platform, day_of_week, hour_of_day
            HAVING post_count >= 3
            ORDER BY avg_engagement DESC
        '''.format(days_back))
        
        results = cursor.fetchall()
        conn.close()
        
        performance_data = {}
        
        for row in results:
            platform = row[0]
            if platform not in performance_data:
                performance_data[platform] = {
                    'best_times': [],
                    'performance_by_day': {},
                    'performance_by_hour': {}
                }
            
            day_of_week = row[1]
            hour_of_day = row[2]
            avg_engagement = row[3] or 0
            avg_views = row[4] or 0
            post_count = row[5]
            
            performance_data[platform]['best_times'].append({
                'day_of_week': day_of_week,
                'hour_of_day': hour_of_day,
                'avg_engagement': avg_engagement,
                'avg_views': avg_views,
                'post_count': post_count
            })
        
        return performance_data
    
    def update_optimal_windows_from_performance(self, performance_data: Dict):
        """Update optimal posting windows based on actual performance data"""
        conn = sqlite3.connect(self.database_path)
        cursor = conn.cursor()
        
        for platform, data in performance_data.items():
            # Get top performing time slots
            best_times = sorted(
                data['best_times'], 
                key=lambda x: x['avg_engagement'], 
                reverse=True
            )[:10]  # Top 10 time slots
            
            for time_slot in best_times:
                # Update or insert optimal window
                cursor.execute('''
                    INSERT OR REPLACE INTO optimal_windows 
                    (platform, day_of_week, start_hour, end_hour, engagement_score, last_updated)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    platform,
                    time_slot['day_of_week'],
                    time_slot['hour_of_day'],
                    time_slot['hour_of_day'] + 1,
                    min(time_slot['avg_engagement'], 1.0),
                    datetime.now()
                ))
        
        conn.commit()
        conn.close()
        logger.info("Optimal windows updated from performance data")
    
    def get_posting_frequency_recommendation(self, platform: str, 
                                           streamer_name: str) -> Dict[str, int]:
        """Get recommended posting frequency for a streamer on a platform"""
        # Get current performance
        conn = sqlite3.connect(self.database_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT AVG(engagement_rate), COUNT(*)
            FROM posting_analytics pa
            JOIN fan_accounts fa ON pa.streamer_name = fa.streamer_name
            WHERE pa.platform = ? AND pa.streamer_name = ?
            AND pa.created_date >= DATE('now', '-30 days')
        ''', (platform, streamer_name))
        
        result = cursor.fetchone()
        conn.close()
        
        avg_engagement = result[0] or 0
        post_count = result[1] or 0
        
        limits = self.posting_limits.get(platform, {'min': 1, 'max': 3, 'optimal': 2})
        
        # Adjust recommendation based on performance
        if avg_engagement > 0.05:  # High engagement
            recommended = min(limits['max'], limits['optimal'] + 1)
        elif avg_engagement > 0.02:  # Medium engagement
            recommended = limits['optimal']
        else:  # Low engagement
            recommended = max(limits['min'], limits['optimal'] - 1)
        
        return {
            'daily_posts': recommended,
            'weekly_posts': recommended * 7,
            'current_engagement': avg_engagement,
            'post_count_last_30_days': post_count
        }
    
    def generate_scheduling_report(self) -> str:
        """Generate comprehensive scheduling report"""
        report = "# Optimal Posting Schedule Report\n\n"
        report += f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        
        # Platform overview
        report += "## Platform Optimal Times\n\n"
        
        for platform in ['tiktok', 'youtube', 'instagram']:
            report += f"### {platform.title()}\n\n"
            windows = self.get_platform_windows(platform)
            
            if windows:
                report += "| Day | Time Window | Engagement Score |\n"
                report += "|-----|-------------|------------------|\n"
                
                days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
                
                for window in windows:
                    day_name = days[window.day_of_week]
                    time_range = f"{window.start_hour:02d}:00 - {window.end_hour:02d}:00"
                    score = f"{window.engagement_score:.2f}"
                    report += f"| {day_name} | {time_range} | {score} |\n"
                
                report += "\n"
            else:
                report += "No optimal windows configured.\n\n"
        
        # Posting frequency recommendations
        report += "## Posting Frequency Recommendations\n\n"
        
        from fan_account_manager import FanAccountManager
        manager = FanAccountManager()
        
        for streamer_name in manager.target_streamers.keys():
            report += f"### {manager.target_streamers[streamer_name]['display_name']}\n\n"
            
            for platform in ['tiktok', 'youtube', 'instagram']:
                freq_rec = self.get_posting_frequency_recommendation(platform, streamer_name)
                report += f"**{platform.title()}**: {freq_rec['daily_posts']} posts/day "
                report += f"({freq_rec['weekly_posts']} posts/week)\n"
            
            report += "\n"
        
        # Calendar preview
        report += "## 7-Day Calendar Preview\n\n"
        calendar = self.create_posting_calendar(7)
        
        for date_key, posts in calendar.items():
            if posts:
                report += f"### {date_key}\n\n"
                for post in posts:
                    time_str = datetime.fromisoformat(post['scheduled_time']).strftime('%H:%M')
                    report += f"- **{time_str}** - {post['platform'].title()}: "
                    report += f"{post['streamer_name']} - {post['title'][:50]}...\n"
                report += "\n"
        
        # Performance insights
        performance_data = self.analyze_posting_performance()
        if performance_data:
            report += "## Performance Insights\n\n"
            
            for platform, data in performance_data.items():
                if data['best_times']:
                    report += f"### {platform.title()} Best Performing Times\n\n"
                    
                    for i, time_slot in enumerate(data['best_times'][:5]):
                        days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
                        day_name = days[time_slot['day_of_week']]
                        hour = time_slot['hour_of_day']
                        engagement = time_slot['avg_engagement']
                        views = time_slot['avg_views']
                        
                        report += f"{i+1}. **{day_name} {hour:02d}:00** - "
                        report += f"Engagement: {engagement:.3f}, Avg Views: {views:.0f}\n"
                    
                    report += "\n"
        
        return report

def main():
    """Main function for testing"""
    scheduler = OptimalScheduler()
    
    # Initialize with default windows
    scheduler.populate_default_windows()
    
    # Test optimal time finding
    print("Finding optimal posting times...")
    
    for platform in ['tiktok', 'youtube', 'instagram']:
        optimal_time = scheduler.get_optimal_posting_time(platform)
        if optimal_time:
            print(f"{platform.title()}: {optimal_time.strftime('%A %Y-%m-%d %H:%M')}")
        else:
            print(f"{platform.title()}: No optimal time found")
    
    # Generate scheduling report
    report = scheduler.generate_scheduling_report()
    with open('scheduling_report.md', 'w') as f:
        f.write(report)
    
    print("\nScheduling report saved to: scheduling_report.md")
    
    # Test calendar creation
    calendar = scheduler.create_posting_calendar(7)
    print(f"\n7-day calendar created with {sum(len(posts) for posts in calendar.values())} scheduled posts")

if __name__ == "__main__":
    main()

