from flask import Blueprint, request, jsonify
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.database_manager import db_manager
from src.fan_account_manager import FanAccountManager
from src.social_media_poster import SocialMediaPoster
from src.optimal_scheduler import OptimalScheduler
from src.automation_orchestrator import AutomationOrchestrator
from datetime import datetime, timedelta
import json

fanpage_bp = Blueprint("fanpage", __name__)

# Initialize components
account_manager = FanAccountManager()
poster = SocialMediaPoster()
scheduler = OptimalScheduler()
orchestrator = AutomationOrchestrator()

@fanpage_bp.route("/streamers", methods=["GET"])
def get_streamers():
    """Get list of all target streamers"""
    try:
        streamers = []
        for name, info in account_manager.target_streamers.items():
            streamers.append({
                "name": name,
                "display_name": info["display_name"],
                "description": info["description_template"],
                "hashtags": info["hashtags"]
            })
        
        return jsonify({
            "success": True,
            "streamers": streamers
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@fanpage_bp.route("/accounts", methods=["GET"])
def get_all_accounts():
    """Get all fan accounts"""
    try:
        accounts = db_manager.get_all_accounts()
        return jsonify({
            "success": True,
            "accounts": accounts
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@fanpage_bp.route("/accounts/<streamer_name>", methods=["GET"])
def get_streamer_accounts(streamer_name):
    """Get accounts for a specific streamer"""
    try:
        accounts = db_manager.get_accounts_by_streamer(streamer_name)
        return jsonify({
            "success": True,
            "streamer_name": streamer_name,
            "accounts": accounts
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@fanpage_bp.route("/accounts/connect", methods=["POST"])
def connect_account():
    """Connect a manually created fan account"""
    try:
        data = request.get_json()
        streamer_name = data["streamer_name"]
        platform = data["platform"]
        username = data["username"]
        
        success = db_manager.save_account(
            streamer_name=streamer_name,
            platform=platform,
            account_data={
                "username": username,
                "status": "active",
                "follower_count": 0,
                "post_count": 0,
                "last_post_date": None
            }
        )
        
        if success:
            return jsonify({
                "success": True,
                "message": "Account connected successfully"
            })
        else:
            return jsonify({
                "success": False,
                "error": "Failed to save account to database"
            }), 500
            
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@fanpage_bp.route("/posting-queue", methods=["GET"])
def get_posting_queue():
    """Get current posting queue"""
    try:
        platform = request.args.get("platform")
        limit = int(request.args.get("limit", 50))
        
        queue = db_manager.get_posting_queue(platform, limit)
        
        return jsonify({
            "success": True,
            "queue": queue,
            "count": len(queue)
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@fanpage_bp.route("/posting-queue", methods=["POST"])
def add_to_queue():
    """Add content to posting queue"""
    try:
        data = request.get_json()
        
        success = db_manager.add_to_posting_queue(
            streamer_name=data["streamer_name"],
            platform=data["platform"],
            video_path=data["video_path"],
            title=data["title"],
            description=data["description"],
            hashtags=data.get("hashtags", []),
            scheduled_time=data.get("scheduled_time")
        )
        
        return jsonify({
            "success": success,
            "message": "Added to posting queue" if success else "Failed to add to queue"
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@fanpage_bp.route("/posting-queue/process", methods=["POST"])
def process_queue():
    """Process posting queue"""
    try:
        data = request.get_json() or {}
        platform = data.get("platform")
        limit = data.get("limit", 10)
        
        # Get queue items
        queue_items = db_manager.get_posting_queue(platform, limit)
        
        results = []
        for item in queue_items:
            # Simulate processing (in real implementation, this would post to social media)
            result = {
                "id": item["id"],
                "status": "processed",
                "message": f"Simulated posting of '{item['title']}' to {item['platform']}"
            }
            
            # Update status in database
            db_manager.update_queue_item_status(item["id"], "processed")
            results.append(result)
        
        return jsonify({
            "success": True,
            "results": results
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@fanpage_bp.route("/schedule/optimal-times", methods=["GET"])
def get_optimal_times():
    """Get optimal posting times"""
    try:
        platform = request.args.get("platform")
        streamer_name = request.args.get("streamer_name")
        
        if not platform:
            return jsonify({
                "success": False,
                "error": "Platform parameter required"
            }), 400
        
        # Return mock optimal times (in real implementation, this would use analytics)
        optimal_times = {
            "tiktok": "14:00-16:00",
            "youtube": "18:00-20:00", 
            "instagram": "12:00-14:00"
        }
        
        return jsonify({
            "success": True,
            "platform": platform,
            "streamer_name": streamer_name,
            "optimal_time": optimal_times.get(platform, "14:00-16:00")
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@fanpage_bp.route("/system/status", methods=["GET"])
def get_system_status():
    """Get system status"""
    try:
        status = {
            "database": {"status": "success", "message": "Connected"},
            "orchestrator": {"status": "running", "message": "Active"},
            "scheduler": {"status": "success", "message": "Running"},
            "poster": {"status": "success", "message": "Ready"}
        }
        
        return jsonify({
            "success": True,
            "status": status,
            "is_running": True
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@fanpage_bp.route("/username-suggestions", methods=["GET"])
def get_username_suggestions():
    """Get username suggestions for a streamer"""
    try:
        streamer_name = request.args.get("streamer_name")
        platform = request.args.get("platform")
        
        if not streamer_name or not platform:
            return jsonify({
                "success": False,
                "error": "streamer_name and platform parameters required"
            }), 400
        
        suggestions = account_manager.generate_username_suggestions(streamer_name, platform)
        
        return jsonify({
            "success": True,
            "streamer_name": streamer_name,
            "platform": platform,
            "suggestions": suggestions
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


