# Fan Page Automation System

An automated fan page management system for Twitch streamers across TikTok, YouTube, and Instagram. This system helps you create, manage, and automate content posting for fan pages dedicated to popular Twitch streamers.

## 🚀 Live Demo

The application is deployed and accessible at: [https://p9hwiqcqy7xj.manus.space](https://p9hwiqcqy7xj.manus.space)

## ✨ Features

- **Multi-Platform Support**: Manage fan accounts across TikTok, YouTube, and Instagram
- **Automated Clip Processing**: Extract and process the most popular clips from Twitch streamers
- **Smart Scheduling**: Optimal posting times for maximum engagement
- **Content Management**: Queue system for organizing and scheduling posts
- **User-Friendly Interface**: Modern web-based dashboard for easy management
- **Account Connection**: Easily connect your manually created fan accounts
- **Analytics Dashboard**: Track performance and engagement metrics

## 🎯 Supported Streamers

The system comes pre-configured for the top 10 most popular Twitch streamers ideal for TikTok content:

1. **Kai Cenat** - Gaming and entertainment content
2. **IShowSpeed** - FIFA and variety gaming
3. **caseoh_** - Horror and wholesome content
4. **Jynxzi** - Rainbow Six Siege highlights
5. **xQc** - Variety gaming and reactions
6. **TimTheTatman** - Family-friendly gaming content
7. **HasanAbi** - Political commentary and reactions
8. **Pokimane** - Wholesome gaming moments
9. **Emiru** - Cosplay and League of Legends
10. **Nmplol** - IRL and lifestyle content

## 🛠️ Technology Stack

### Backend
- **Flask** - Python web framework
- **SQLite** with WAL mode - Database with thread-safe operations
- **Selenium** - Browser automation for account management
- **FFmpeg** - Video processing and format conversion

### Frontend
- **React** - Modern UI framework
- **Vite** - Fast build tool
- **Tailwind CSS** - Utility-first CSS framework
- **Lucide React** - Beautiful icons

### APIs & Integration
- **Twitch API** - Clip extraction and streamer data
- **YouTube Data API** - Video uploads and management
- **TikTok API** - Content posting (when available)
- **Instagram Basic Display API** - Content management

## 📦 Installation

### Prerequisites
- Python 3.11+
- Node.js 20+
- FFmpeg
- Chrome/Chromium browser

### Local Development Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/aaugustin67-dotcom/fan-page-automation.git
   cd fan-page-automation
   ```

2. **Set up Python environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Install system dependencies**
   ```bash
   # Ubuntu/Debian
   sudo apt update
   sudo apt install ffmpeg chromium-browser
   
   # macOS
   brew install ffmpeg
   brew install --cask google-chrome
   ```

4. **Set up frontend**
   ```bash
   cd fan-page-frontend
   npm install
   npm run build
   cp -r dist/* ../src/static/
   cd ..
   ```

5. **Run the application**
   ```bash
   cd src
   python main.py
   ```

6. **Access the application**
   Open your browser and navigate to `http://localhost:5000`

## 🔧 Configuration

### Environment Variables
Create a `.env` file in the root directory:

```env
# Twitch API
TWITCH_CLIENT_ID=your_twitch_client_id
TWITCH_CLIENT_SECRET=your_twitch_client_secret

# YouTube API
YOUTUBE_API_KEY=your_youtube_api_key

# Database
DATABASE_PATH=fan_accounts.db

# Flask
FLASK_ENV=development
FLASK_DEBUG=True
```

### API Setup

1. **Twitch API**
   - Register at [Twitch Developers](https://dev.twitch.tv/)
   - Create an application and get Client ID and Secret

2. **YouTube API**
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Enable YouTube Data API v3
   - Create credentials and download JSON file

3. **Instagram API**
   - Set up Instagram Basic Display API
   - Register your application with Facebook for Developers

## 📱 Usage

### 1. Connect Your Accounts
- Navigate to the "Accounts" tab
- Click "Connect Account"
- Select streamer and platform
- Enter your account username

### 2. Configure Settings
- Go to "Settings" tab
- Adjust clip processing parameters
- Set posting frequency limits
- Configure content filtering keywords

### 3. Manage Posting Queue
- View scheduled posts in "Posting Queue"
- Add manual posts or let the system auto-generate
- Process queue to publish content

### 4. Monitor Performance
- Check "Dashboard" for overview statistics
- View optimal posting times in "Schedule"
- Track engagement and growth metrics

## 🔄 Automation Workflow

1. **Clip Extraction**: System fetches top clips from Twitch streamers
2. **Content Processing**: Videos are formatted for each platform (aspect ratios, durations)
3. **Caption Generation**: AI-generated captions and descriptions
4. **Optimal Scheduling**: Posts are scheduled for maximum engagement
5. **Cross-Platform Publishing**: Content is posted to TikTok, YouTube, and Instagram
6. **Performance Tracking**: Analytics and engagement metrics are collected

## 🚨 Important Notes

### Terms of Service Compliance
- **Manual Account Creation**: Due to platform security measures, accounts must be created manually
- **Rate Limiting**: The system respects platform rate limits and posting guidelines
- **Content Guidelines**: Ensure all content complies with platform community guidelines
- **Copyright**: Only use clips you have permission to repost

### Security & Privacy
- Account credentials are stored securely with encryption
- Database uses WAL mode for better concurrency and data integrity
- All API communications use secure HTTPS connections
- Regular security updates and dependency management

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## ⚠️ Disclaimer

This tool is for educational and legitimate fan page management purposes. Users are responsible for:
- Complying with all platform Terms of Service
- Respecting copyright and intellectual property rights
- Following community guidelines and content policies
- Obtaining necessary permissions for content reposting

## 🆘 Support

If you encounter any issues or have questions:
1. Check the [Issues](https://github.com/aaugustin67-dotcom/fan-page-automation/issues) page
2. Create a new issue with detailed information
3. Join our community discussions

## 🙏 Acknowledgments

- Twitch streamers who create amazing content
- Open source community for tools and libraries
- Platform APIs that make automation possible

---

**Made with ❤️ for the streaming community**

