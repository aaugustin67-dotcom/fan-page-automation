#!/usr/bin/env python3
"""
Social Media Poster
Handles automated posting to TikTok, YouTube, and Instagram fan accounts
"""

import os
import json
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import requests
import sqlite3
from pathlib import Path
import subprocess

# Browser automation imports
try:
    from selenium import webdriver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.keys import Keys
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False
    logger.warning("Selenium not available - browser automation disabled")

# YouTube API imports
try:
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    YOUTUBE_API_AVAILABLE = True
except ImportError:
    YOUTUBE_API_AVAILABLE = False

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class YouTubePoster:
    """Handles YouTube video uploads using official API"""
    
    def __init__(self, credentials_file: str = "youtube_credentials.json"):
        self.credentials_file = credentials_file
        self.scopes = ['https://www.googleapis.com/auth/youtube.upload']
        self.api_service_name = 'youtube'
        self.api_version = 'v3'
        self.youtube = None
        
        if YOUTUBE_API_AVAILABLE:
            self.authenticate()
    
    def authenticate(self):
        """Authenticate with YouTube API"""
        creds = None
        token_file = 'youtube_token.json'
        
        if os.path.exists(token_file):
            creds = Credentials.from_authorized_user_file(token_file, self.scopes)
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if os.path.exists(self.credentials_file):
                    flow = InstalledAppFlow.from_client_secrets_file(
                        self.credentials_file, self.scopes)
                    creds = flow.run_local_server(port=0)
                else:
                    logger.error(f"YouTube credentials file not found: {self.credentials_file}")
                    return False
            
            # Save the credentials for the next run
            with open(token_file, 'w') as token:
                token.write(creds.to_json())
        
        self.youtube = build(self.api_service_name, self.api_version, credentials=creds)
        logger.info("YouTube API authenticated successfully")
        return True
    
    def upload_video(self, video_path: str, title: str, description: str, 
                    tags: List[str], category_id: str = "20", 
                    privacy_status: str = "public") -> Optional[str]:
        """Upload video to YouTube"""
        if not self.youtube:
            logger.error("YouTube API not authenticated")
            return None
        
        try:
            body = {
                'snippet': {
                    'title': title,
                    'description': description,
                    'tags': tags,
                    'categoryId': category_id
                },
                'status': {
                    'privacyStatus': privacy_status
                }
            }
            
            # Call the API's videos.insert method to create and upload the video
            media = MediaFileUpload(video_path, chunksize=-1, resumable=True)
            insert_request = self.youtube.videos().insert(
                part=','.join(body.keys()),
                body=body,
                media_body=media
            )
            
            video_id = None
            response = None
            error = None
            retry = 0
            
            while response is None:
                try:
                    status, response = insert_request.next_chunk()
                    if response is not None:
                        if 'id' in response:
                            video_id = response['id']
                            logger.info(f"Video uploaded successfully: https://youtube.com/watch?v={video_id}")
                            return f"https://youtube.com/watch?v={video_id}"
                        else:
                            logger.error(f"Upload failed: {response}")
                            return None
                except HttpError as e:
                    if e.resp.status in [500, 502, 503, 504]:
                        logger.warning(f"Retriable HTTP error {e.resp.status}: {e}")
                        retry += 1
                        if retry > 5:
                            logger.error("Max retries exceeded")
                            return None
                        time.sleep(2 ** retry)
                    else:
                        logger.error(f"HTTP error {e.resp.status}: {e}")
                        return None
                except Exception as e:
                    logger.error(f"Unexpected error: {e}")
                    return None
            
        except Exception as e:
            logger.error(f"Failed to upload video to YouTube: {e}")
            return None

class BrowserPoster:
    """Handles browser-based posting for TikTok and Instagram"""
    
    def __init__(self, headless: bool = True):
        self.headless = headless
        self.driver = None
        
        if not SELENIUM_AVAILABLE:
            logger.error("Selenium not available - browser posting disabled")
            return
        
        self.setup_driver()
    
    def setup_driver(self):
        """Setup Chrome WebDriver"""
        try:
            chrome_options = Options()
            if self.headless:
                chrome_options.add_argument("--headless")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--window-size=1920,1080")
            
            self.driver = webdriver.Chrome(options=chrome_options)
            logger.info("Chrome WebDriver initialized")
            
        except Exception as e:
            logger.error(f"Failed to setup WebDriver: {e}")
            self.driver = None
    
    def login_tiktok(self, username: str, password: str) -> bool:
        """Login to TikTok (placeholder - requires manual implementation)"""
        if not self.driver:
            return False
        
        try:
            self.driver.get("https://www.tiktok.com/login")
            time.sleep(3)
            
            # This is a placeholder - actual implementation would need to handle
            # TikTok's complex login flow, captchas, and security measures
            logger.warning("TikTok login requires manual implementation due to security measures")
            return False
            
        except Exception as e:
            logger.error(f"TikTok login failed: {e}")
            return False
    
    def post_to_tiktok(self, video_path: str, title: str, hashtags: List[str]) -> Optional[str]:
        """Post video to TikTok (placeholder - high risk of ToS violation)"""
        logger.warning("TikTok automated posting is not recommended due to ToS violations")
        logger.info(f"Would post: {video_path} with title: {title}")
        return None
    
    def login_instagram(self, username: str, password: str) -> bool:
        """Login to Instagram (placeholder)"""
        if not self.driver:
            return False
        
        try:
            self.driver.get("https://www.instagram.com/accounts/login/")
            time.sleep(3)
            
            # Placeholder - actual implementation would need to handle Instagram's security
            logger.warning("Instagram login requires manual implementation due to security measures")
            return False
            
        except Exception as e:
            logger.error(f"Instagram login failed: {e}")
            return False
    
    def post_to_instagram(self, video_path: str, caption: str) -> Optional[str]:
        """Post video to Instagram (placeholder)"""
        logger.warning("Instagram automated posting is not recommended due to ToS violations")
        logger.info(f"Would post: {video_path} with caption: {caption}")
        return None
    
    def cleanup(self):
        """Close browser driver"""
        if self.driver:
            self.driver.quit()
            logger.info("Browser driver closed")

class SocialMediaPoster:
    """Main class for coordinating posts across all platforms"""
    
    def __init__(self, database_path: str = "fan_accounts.db"):
        self.database_path = database_path
        self.youtube_poster = YouTubePoster() if YOUTUBE_API_AVAILABLE else None
        self.browser_poster = BrowserPoster() if SELENIUM_AVAILABLE else None
        
        # Platform posting strategies
        self.posting_strategies = {
            'youtube': self.post_to_youtube,
            'tiktok': self.post_to_tiktok_manual,  # Manual process due to ToS
            'instagram': self.post_to_instagram_manual  # Manual process due to ToS
        }
    
    def post_to_youtube(self, account_info: Dict, video_path: str, title: str, 
                       description: str, hashtags: List[str]) -> Optional[str]:
        """Post video to YouTube using official API"""
        if not self.youtube_poster:
            logger.error("YouTube API not available")
            return None
        
        # Format title for YouTube Shorts
        if "#Shorts" not in title and "#shorts" not in title:
            title += " #Shorts"
        
        # Limit title length
        if len(title) > 100:
            title = title[:97] + "..."
        
        # Format description with hashtags
        full_description = f"{description}\n\n" + " ".join(hashtags)
        if len(full_description) > 5000:
            full_description = full_description[:4997] + "..."
        
        return self.youtube_poster.upload_video(
            video_path=video_path,
            title=title,
            description=full_description,
            tags=hashtags,
            category_id="20",  # Gaming category
            privacy_status="public"
        )
    
    def post_to_tiktok_manual(self, account_info: Dict, video_path: str, 
                             title: str, description: str, hashtags: List[str]) -> Optional[str]:
        """Prepare TikTok post for manual upload"""
        logger.info("Preparing TikTok post for manual upload...")
        
        # Create manual posting instructions
        instructions = {
            'platform': 'tiktok',
            'account': account_info.get('username', 'Unknown'),
            'video_path': video_path,
            'title': title,
            'description': description,
            'hashtags': hashtags,
            'instructions': [
                "1. Open TikTok app or web version",
                "2. Login to account: " + account_info.get('username', 'Unknown'),
                "3. Click '+' to create new post",
                "4. Upload video file: " + os.path.basename(video_path),
                "5. Add caption with hashtags",
                "6. Set privacy to Public",
                "7. Post the video",
                "8. Copy the post URL and update the system"
            ]
        }
        
        # Save instructions to file
        instructions_file = f"manual_post_instructions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(instructions_file, 'w') as f:
            json.dump(instructions, f, indent=2)
        
        logger.info(f"Manual posting instructions saved to: {instructions_file}")
        return "manual_posting_required"
    
    def post_to_instagram_manual(self, account_info: Dict, video_path: str, 
                                title: str, description: str, hashtags: List[str]) -> Optional[str]:
        """Prepare Instagram post for manual upload"""
        logger.info("Preparing Instagram Reel for manual upload...")
        
        # Create manual posting instructions
        instructions = {
            'platform': 'instagram',
            'account': account_info.get('username', 'Unknown'),
            'video_path': video_path,
            'title': title,
            'description': description,
            'hashtags': hashtags,
            'instructions': [
                "1. Open Instagram app",
                "2. Login to account: " + account_info.get('username', 'Unknown'),
                "3. Tap '+' and select 'Reel'",
                "4. Upload video file: " + os.path.basename(video_path),
                "5. Add caption with hashtags",
                "6. Set to Public",
                "7. Share the Reel",
                "8. Copy the post URL and update the system"
            ]
        }
        
        # Save instructions to file
        instructions_file = f"manual_post_instructions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(instructions_file, 'w') as f:
            json.dump(instructions, f, indent=2)
        
        logger.info(f"Manual posting instructions saved to: {instructions_file}")
        return "manual_posting_required"
    
    def process_posting_queue(self, platform: str = None, limit: int = 10) -> Dict[str, int]:
        """Process pending posts from the queue"""
        from fan_account_manager import FanAccountManager
        
        manager = FanAccountManager(self.database_path)
        queue_items = manager.get_posting_queue(platform, limit)
        
        results = {
            'processed': 0,
            'successful': 0,
            'failed': 0,
            'manual_required': 0
        }
        
        for item in queue_items:
            try:
                results['processed'] += 1
                
                # Get account info
                account_info = {
                    'username': item['username'],
                    'platform': item['platform']
                }
                
                # Get posting strategy for platform
                posting_func = self.posting_strategies.get(item['platform'])
                if not posting_func:
                    logger.error(f"No posting strategy for platform: {item['platform']}")
                    manager.update_posting_status(item['id'], 'failed')
                    results['failed'] += 1
                    continue
                
                # Attempt to post
                post_url = posting_func(
                    account_info=account_info,
                    video_path=item['video_path'],
                    title=item['title'],
                    description=item['description'],
                    hashtags=item['hashtags']
                )
                
                if post_url == "manual_posting_required":
                    manager.update_posting_status(item['id'], 'manual_required')
                    results['manual_required'] += 1
                elif post_url:
                    manager.update_posting_status(item['id'], 'posted', post_url)
                    results['successful'] += 1
                    logger.info(f"Successfully posted to {item['platform']}: {post_url}")
                else:
                    manager.update_posting_status(item['id'], 'failed')
                    results['failed'] += 1
                
                # Add delay between posts to avoid rate limiting
                time.sleep(5)
                
            except Exception as e:
                logger.error(f"Error processing queue item {item['id']}: {e}")
                manager.update_posting_status(item['id'], 'failed')
                results['failed'] += 1
        
        return results
    
    def create_posting_workflow(self, streamer_name: str, video_path: str, 
                               platforms: List[str] = None) -> bool:
        """Create a complete posting workflow for a video across platforms"""
        if platforms is None:
            platforms = ['youtube', 'tiktok', 'instagram']
        
        from fan_account_manager import FanAccountManager
        manager = FanAccountManager(self.database_path)
        
        # Get streamer info
        if streamer_name not in manager.target_streamers:
            logger.error(f"Unknown streamer: {streamer_name}")
            return False
        
        streamer_info = manager.target_streamers[streamer_name]
        
        # Generate content metadata
        base_title = f"{streamer_info['display_name']} Epic Moment!"
        base_description = f"Amazing clip from {streamer_info['display_name']}'s stream!"
        hashtags = streamer_info['hashtags']
        
        # Schedule posts for each platform
        success_count = 0
        for platform in platforms:
            # Customize content for platform
            if platform == 'youtube':
                title = f"{base_title} #Shorts"
                description = f"{base_description}\n\nWatch live: twitch.tv/{streamer_name}"
            elif platform == 'tiktok':
                title = base_title[:100]  # TikTok title limit
                description = base_description
            elif platform == 'instagram':
                title = base_title
                description = f"{base_description} #Reels"
            
            # Add to posting queue
            scheduled_time = datetime.now() + timedelta(minutes=success_count * 10)
            
            if manager.add_to_posting_queue(
                streamer_name=streamer_name,
                platform=platform,
                video_path=video_path,
                title=title,
                description=description,
                hashtags=hashtags,
                scheduled_time=scheduled_time
            ):
                success_count += 1
        
        logger.info(f"Created posting workflow for {streamer_name}: {success_count}/{len(platforms)} platforms")
        return success_count > 0
    
    def cleanup(self):
        """Cleanup resources"""
        if self.browser_poster:
            self.browser_poster.cleanup()

def main():
    """Main function for testing"""
    poster = SocialMediaPoster()
    
    # Test posting queue processing
    print("Processing posting queue...")
    results = poster.process_posting_queue(limit=5)
    
    print(f"Queue processing results:")
    print(f"  Processed: {results['processed']}")
    print(f"  Successful: {results['successful']}")
    print(f"  Failed: {results['failed']}")
    print(f"  Manual required: {results['manual_required']}")
    
    # Cleanup
    poster.cleanup()

if __name__ == "__main__":
    main()

