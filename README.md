# Finance Research Chatbot

A finance research chatbot that does web research, streams answers, and creates reports with chat history.

## Quick Start

### Prerequisites

- Node.js (v18 or higher)
- Python (v3.10 or higher)
- Docker and Docker Compose
- Git

### 1. Clone the Repository

```bash
git clone <your-repository-url>
cd Decode-Task
```

### 2. Environment Setup

#### Backend Environment
```bash
cd backend
cp env.example .env
```

Edit `.env` with your database credentials:
```
DATABASE_URL="postgresql://username:password@localhost:5432/deqode"
JWT_SECRET="your-jwt-secret-key"
```

#### Frontend Environment
```bash
cd frontend
cp env.example .env.local
```

#### Agent Environment
```bash
cd agent
cp env.example .env
```

Edit `.env` with your API keys:
```
PROVIDER=openrouter
OPENROUTER_API_KEY=your-openrouter-api-key-here
MODEL=meta-llama/llama-3.1-70b-instruct
OR_REFERER=http://localhost
OR_TITLE=Finance_Research_Chatbot
TAVILY_API_KEY=your-tavily-api-key-here
```

### 3. Install Dependencies

#### Backend (NestJS)
```bash
cd backend
npm install
```

#### Frontend (Next.js)
```bash
cd frontend
npm install
```

#### Agent (Python)
```bash
cd agent
pip3 install -r requirements.txt
```

### 4. Database Setup

#### Using Docker (Recommended)
```bash
# Start PostgreSQL and Redis
docker-compose up -d db redis

# Wait for services to start, then run migrations
cd backend
npx prisma migrate dev
npx prisma generate
```

#### Manual Setup
```bash
# Install PostgreSQL and Redis locally
# Create database: deqode
# Update DATABASE_URL in backend/.env
```

### 5. Start the Application

#### Option 1: Docker Compose (All Services)
```bash
# From project root
docker-compose up --build
```

#### Option 2: Manual Start (Development)
```bash
# Terminal 1: Backend
cd backend
npm run start:dev

# Terminal 2: Frontend
cd frontend
npm run dev

# Terminal 3: Agent
cd agent
python3 -m uvicorn main:app --host 0.0.0.0 --port 8000
```

### 6. Access the Application

- Frontend: http://localhost:3000
- Backend API: http://localhost:3001
- Agent Service: http://localhost:8000

## Testing the Application

### 1. User Registration
1. Open http://localhost:3000
2. Click "Register" and create an account
3. Check email and password requirements

### 2. Basic Chat Functionality
1. Login with your credentials
2. Create a new thread (e.g., "Banking Analysis")
3. Ask a financial question: "What are the top 5 banks in India by market cap?"
4. Watch the streaming response with thinking process

### 3. Thread Management
1. Create multiple threads for different topics
2. Switch between threads to check persistence
3. Make sure conversation history is maintained

### 4. Source Citations
1. Ask a research question
2. Check that sources appear in the right panel
3. Click on source links to verify they work
4. Make sure sources are saved for future reference

### 5. Report Export
1. Finish a research conversation
2. Click "Export as Markdown" or "Export as HTML"
3. Check the downloaded report has:
   - Full conversation
   - Source citations
   - Good formatting

### 6. Memory System
1. Ask a follow-up question in the same thread
2. Check the system references previous context
3. Make sure relevant information is retrieved

## Configuration

### API Keys Required

1. **OpenRouter API Key** (for LLM)
   - Sign up at https://openrouter.ai/
   - Get API key from dashboard
   - Add to `agent/.env`

2. **Tavily API Key** (for web search)
   - Sign up at https://tavily.com/
   - Get API key from dashboard
   - Add to `agent/.env`

### Alternative LLM Providers

#### Groq (Alternative)
PROVIDER=groq
GROQ_API_KEY=your-groq-api-key-here
MODEL=llama-3.1-70b-versatile

#### OpenAI (Alternative)
PROVIDER=openai
OPENAI_API_KEY=your-openai-api-key-here
MODEL=gpt-4

## Architecture

### Tech Stack
- Frontend: Next.js 14, React 18, Material-UI
- Backend: NestJS, Prisma ORM, PostgreSQL
- Agent: FastAPI, Python, LangGraph
- Database: PostgreSQL with pgvector
- Cache: Redis
- Containerization: Docker, Docker Compose

### Project Structure
Decode-Task/
├── frontend/          # Next.js Frontend
├── backend/           # NestJS Backend
├── agent/             # Python FastAPI Agent
├── tests/             # Test Suite
├── demo/              # Demo Scripts
├── docker-compose.yml # Container Orchestration
└── README.md         # This File

### Key Features
- Real-time streaming responses
- Multi-step research with LangGraph
- Persistent memory system
- Source citations
- Thread management
- Report export
- JWT authentication
- Responsive UI

## Running Tests

### Backend Tests
```bash
cd backend
npm run test
npm run test:e2e
```

### Agent Tests
```bash
cd agent
python3 -m pytest
```

### Full Test Suite
```bash
# Run from project root directory
cd /path/to/Decode-Task
python3 tests/run_tests.py
```
#### 1. Start All Services
```bash
# Terminal 1: Backend (NestJS)
cd backend
npm run start:dev

# Terminal 2: Agent (Python FastAPI)
cd agent
python3 -m uvicorn main:app --host 0.0.0.0 --port 8000

# Terminal 3: Frontend (Next.js)
cd frontend
npm run dev
```

#### 2. Test Service Health
```bash
# Test backend health
curl http://localhost:3001/health

# Test agent health
curl http://localhost:8000/health

# Test frontend (open in browser)
open http://localhost:3000
```

#### 3. Test Core Functionality
```bash
# Test user registration
curl -X POST http://localhost:3001/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "password": "password123"}'

# Test agent research capabilities
curl -X POST http://localhost:8000/chat/research \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the top banks in India?", "thread_id": "test-123"}'
```

#### 4. Run the Demo Script
```bash
# Run the HDFC Bank analysis demo
python3 demo/hdfc_bank_analysis.py
```

## Demo Script

The project includes a demo script that shows the complete functionality by analyzing HDFC Bank's valuation compared to its peers.

### Running the Demo

1. Ensure all services are running:
   - Backend: http://localhost:3001
   - Agent: http://localhost:8000
   - Frontend: http://localhost:3000

2. Run the demo script:
   ```bash
   python3 demo/hdfc_bank_analysis.py
   ```

### What the Demo Does

1. **Service Health Check**: Checks that backend and agent services are running
2. **User Authentication**: Registers/logs in a demo user
3. **Thread Creation**: Creates a new analysis thread
4. **Query Processing**: Sends the HDFC Bank analysis query
5. **Real-time Streaming**: Shows the thinking process and analysis in real-time
6. **Source Display**: Lists all research sources used
7. **Report Export**: Exports the analysis as Markdown and HTML reports

### Demo Query

The script uses this specific query as requested in the task:
"Is HDFC Bank undervalued vs peers in last 2 quarters? Provide detailed analysis with sources."

### Output Files

After running the demo, you'll find:
- `hdfc_bank_analysis_[timestamp].md` - Markdown report
- `hdfc_bank_analysis_[timestamp].html` - HTML report

## Docker Commands

### Development
```bash
# Start all services
docker-compose up --build

# Start specific services
docker-compose up db redis
docker-compose up backend
docker-compose up agent
docker-compose up frontend

# View logs
docker-compose logs -f [service-name]

# Stop services
docker-compose down
```

### Production
```bash
# Build and start in production mode
docker-compose -f docker-compose.prod.yml up --build -d
```

## Troubleshooting

### Common Issues

#### 1. Port Already in Use
```bash
# Check what's using the port
lsof -i :3000
lsof -i :3001
lsof -i :8000

# Kill the process
kill -9 <PID>
```

#### 2. Database Connection Issues
```bash
# Check PostgreSQL status
docker-compose ps db

# View database logs
docker-compose logs db

# Reset database
docker-compose down -v
docker-compose up -d db
```

#### 3. API Key Issues
- Check API keys are set in environment files
- Check API key permissions and quotas
- Test API keys independently

#### 4. Memory Issues
```bash
# Check system resources
docker stats

# Increase Docker memory limits
# In Docker Desktop: Settings > Resources > Memory
```

### Health Checks
```bash
# Backend health
curl http://localhost:3001/health

# Agent health
curl http://localhost:8000/health

# Frontend (check browser console)
```

## Performance Optimization

### For Development
- Use `npm run dev` for hot reloading
- Enable Docker layer caching
- Use `.env.local` for local overrides

### For Production
- Use `npm run build` for optimized builds
- Enable gzip compression
- Use CDN for static assets
- Monitor memory usage

## Security Considerations

- Never commit API keys to version control
- Use environment variables for sensitive data
- Implement rate limiting for API endpoints
- Use HTTPS in production
- Regularly update dependencies

## Development Guidelines

### Code Style
- Follow TypeScript/JavaScript best practices
- Use meaningful variable and function names
- Add comments for complex logic
- Maintain consistent indentation

### Git Workflow
```bash
# Create feature branch
git checkout -b feature/new-feature

# Commit changes
git add .
git commit -m "Add new feature"

# Push to remote
git push origin feature/new-feature
```

### Testing
- Write unit tests for new features
- Test API endpoints manually
- Verify UI functionality
- Check error handling

## Deployment

### Production Environment
1. Set up production database
2. Configure environment variables
3. Build and deploy containers
4. Set up reverse proxy (nginx)
5. Configure SSL certificates
6. Set up monitoring and logging

### Environment Variables (Production)
```
NODE_ENV=production
DATABASE_URL=postgresql://user:pass@prod-db:5432/deqode
JWT_SECRET=strong-production-secret
OPENROUTER_API_KEY=your-production-api-key
TAVILY_API_KEY=your-production-tavily-key
```

## Additional Resources

### Documentation
- [Next.js Documentation](https://nextjs.org/docs)
- [NestJS Documentation](https://docs.nestjs.com/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Prisma Documentation](https://www.prisma.io/docs)

### API References
- [OpenRouter API](https://openrouter.ai/docs)
- [Tavily API](https://docs.tavily.com/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Support

If you encounter any issues:

1. Check the troubleshooting section
2. Review the logs for error messages
3. Verify all environment variables are set
4. Ensure all services are running
5. Check network connectivity

For additional help, please create an issue in the repository.

---

**Built for Finance Research**