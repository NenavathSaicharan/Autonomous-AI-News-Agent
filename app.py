from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.gzip import GZipMiddleware
from starlette.responses import Response
from pydantic import BaseModel
from typing import List, Dict, Optional, Any
import asyncio
import logging
from datetime import datetime, timedelta
import json
import uvicorn
from contextlib import asynccontextmanager

# Import your backend modules
from web_scrapper import AdvancedWebScraper
from databse_manager import DatabaseManager
from ai_models import MultiLLMProcessor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global instances
db_manager = None
ai_processor = None
web_scraper = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and cleanup resources"""
    global db_manager, ai_processor, web_scraper
    
    # Initialize components
    logger.info("Initializing News AI Agent...")
    db_manager = DatabaseManager()
    ai_processor = MultiLLMProcessor()
    web_scraper = AdvancedWebScraper(chromedriver_path=r'C:\Users\Mahendra\Downloads\chromedriver-win64 (1)\chromedriver-win64\chromedriver.exe')
    
    # Start background tasks
    asyncio.create_task(periodic_scraping())
    asyncio.create_task(periodic_analysis())
    asyncio.create_task(periodic_publishing())
    
    logger.info("News AI Agent initialized successfully!")
    yield
    
    # Cleanup
    if web_scraper:
        web_scraper.close()
    logger.info("Resources cleaned up")

# Initialize FastAPI app
app = FastAPI(
    title="News AI Agent - Autonomous Blog System",
    description="AI-powered autonomous news scraping, analysis, and publishing system",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add GZip middleware for better performance
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Custom static file handler to prevent caching
class NoCacheStaticFiles(StaticFiles):
    async def __call__(self, scope, receive, send):
        async def wrapped_send(message):
            if message["type"] == "http.response.start":
                message.setdefault("headers", [])
                message["headers"].extend([
                    (b"Cache-Control", b"no-cache, no-store, must-revalidate"),
                    (b"Pragma", b"no-cache"),
                    (b"Expires", b"0"),
                ])
            await send(message)
        
        await super().__call__(scope, receive, wrapped_send)

# Mount static files directory with no caching
app.mount("/static", NoCacheStaticFiles(directory="static"), name="static")

# Pydantic models
class ArticleResponse(BaseModel):
    id: int
    title: str
    url: str
    content: str
    published_date: datetime
    category: str
    location: str
    scraped_date: datetime

class AnalysisResponse(BaseModel):
    article_id: int
    sentiment_score: float
    credibility_score: float
    bias_score: float
    fact_check_status: str
    summary: str
    keywords: List[str]
    topics: List[str]
    analysis_date: datetime

class PublishedContentResponse(BaseModel):
    id: int
    article_id: int
    blog_title: str
    seo_keywords: str
    meta_description: str
    published_url: str
    publish_date: datetime
    views: int
    engagement_score: float

class ScrapeRequest(BaseModel):
    max_articles_per_source: int = 20
    sources: Optional[List[str]] = None

class AnalysisRequest(BaseModel):
    article_ids: Optional[List[int]] = None
    limit: int = 10

class StatisticsResponse(BaseModel):
    total_articles: int
    analyzed_articles: int
    published_articles: int
    average_credibility: float
    sentiment_distribution: Dict[str, int]
    category_distribution: Dict[str, int]
    recent_activity: Dict[str, int]

# Background task functions
async def periodic_scraping():
    """Background task for periodic news scraping"""
    while True:
        try:
            logger.info("Starting periodic scraping...")
            articles = web_scraper.scrape_all_sources(max_articles_per_source=15)
            
            saved_count = 0
            for article in articles:
                # Check if article already exists
                if not db_manager.article_exists(article['url']):
                    article_id = db_manager.save_article(
                        title=article['title'],
                        url=article['url'],
                        content=article['content'],
                        published_date=article['published_date'],
                        category=article['category'],
                        location=article['location']
                    )
                    if article_id:
                        saved_count += 1
            
            logger.info(f"Saved {saved_count} new articles")
            
        except Exception as e:
            logger.error(f"Error in periodic scraping: {e}")
        
        # Wait 2 hours before next scraping
        await asyncio.sleep(7200)

async def periodic_analysis():
    """Background task for periodic article analysis"""
    while True:
        try:
            logger.info("Starting periodic analysis...")
            unanalyzed_articles = db_manager.get_unanalyzed_articles(limit=20)
            
            for article in unanalyzed_articles:
                article_id, title, content, url, published_date = article
                
                # Perform AI analysis
                sentiment_result = ai_processor.analyze_sentiment(content)
                credibility_score = ai_processor.assess_credibility(title, content, url)
                bias_result = ai_processor.detect_bias(content)
                fact_check_result = ai_processor.fact_check_indicators(content)
                summary = ai_processor.generate_summary(content)
                keywords = ai_processor.extract_keywords(title + " " + content)
                topics = ai_processor.classify_topic(title, content)
                
                # Save analysis
                db_manager.save_analysis(
                    article_id=article_id,
                    sentiment_score=sentiment_result['sentiment_score'],
                    credibility_score=credibility_score,
                    bias_score=bias_result['bias_score'],
                    fact_check_status=fact_check_result['status'],
                    summary=summary,
                    keywords=json.dumps(keywords),
                    topics=json.dumps(topics)
                )
            
            logger.info(f"Analyzed {len(unanalyzed_articles)} articles")
            
        except Exception as e:
            logger.error(f"Error in periodic analysis: {e}")
        
        # Wait 1 hour before next analysis
        await asyncio.sleep(3600)

async def periodic_publishing():
    """Background task for periodic content publishing"""
    while True:
        try:
            logger.info("Starting periodic publishing...")
            unpublished_articles = db_manager.get_analyzed_unpublished_articles(limit=10)
            
            for article in unpublished_articles:
                article_id, title, content, summary, keywords_str, credibility_score = article
                keywords = json.loads(keywords_str) if keywords_str else []
                
                # Generate SEO-optimized content
                seo_content = ai_processor.generate_seo_content(title, content, summary, keywords)
                
                # Create published URL (you can customize this logic)
                published_url = f"/blog/article/{article_id}"
                
                # Save published content
                db_manager.save_published_content(
                    article_id=article_id,
                    blog_title=seo_content['seo_title'],
                    blog_content=seo_content['blog_content'],
                    seo_keywords=seo_content['seo_keywords'],
                    meta_description=seo_content['meta_description'],
                    published_url=published_url
                )
            
            logger.info(f"Published {len(unpublished_articles)} articles")
            
        except Exception as e:
            logger.error(f"Error in periodic publishing: {e}")
        
        # Wait 3 hours before next publishing
        await asyncio.sleep(10800)

# API Endpoints

@app.get("/", response_class=FileResponse)
async def root():
    """Serve the main frontend HTML file"""
    return FileResponse("static/index1.html")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now(),
        "components": {
            "database": "connected" if db_manager else "disconnected",
            "ai_processor": "loaded" if ai_processor else "not_loaded",
            "web_scraper": "ready" if web_scraper else "not_ready"
        }
    }

@app.get("/statistics", response_model=StatisticsResponse)
async def get_statistics():
    """Get comprehensive system statistics"""
    try:
        connection = db_manager.create_connection()
        if not connection:
            raise HTTPException(status_code=500, detail="Database connection failed")
        
        cursor = connection.cursor()
        
        # Total articles
        cursor.execute("SELECT COUNT(*) FROM news_articles")
        total_articles = cursor.fetchone()[0]
        
        # Analyzed articles
        cursor.execute("SELECT COUNT(*) FROM article_analysis")
        analyzed_articles = cursor.fetchone()[0]
        
        # Published articles
        cursor.execute("SELECT COUNT(*) FROM published_content")
        published_articles = cursor.fetchone()[0]
        
        # Average credibility
        cursor.execute("SELECT AVG(credibility_score) FROM article_analysis")
        avg_credibility = cursor.fetchone()[0] or 0
        
        # Sentiment distribution
        cursor.execute("""
            SELECT 
                CASE 
                    WHEN sentiment_score > 0.3 THEN 'positive'
                    WHEN sentiment_score < -0.3 THEN 'negative'
                    ELSE 'neutral'
                END as sentiment,
                COUNT(*) as count
            FROM article_analysis 
            GROUP BY sentiment
        """)
        sentiment_dist = {row[0]: row[1] for row in cursor.fetchall()}
        
        # Category distribution
        cursor.execute("SELECT category, COUNT(*) FROM news_articles GROUP BY category")
        category_dist = {row[0]: row[1] for row in cursor.fetchall()}
        
        # Recent activity (last 7 days)
        cursor.execute("""
            SELECT DATE(scraped_date) as date, COUNT(*) as count 
            FROM news_articles 
            WHERE scraped_date >= DATE_SUB(NOW(), INTERVAL 7 DAY)
            GROUP BY DATE(scraped_date)
            ORDER BY date DESC
        """)
        recent_activity = {str(row[0]): row[1] for row in cursor.fetchall()}
        
        cursor.close()
        connection.close()
        
        return StatisticsResponse(
            total_articles=total_articles,
            analyzed_articles=analyzed_articles,
            published_articles=published_articles,
            average_credibility=round(avg_credibility, 3),
            sentiment_distribution=sentiment_dist,
            category_distribution=category_dist,
            recent_activity=recent_activity
        )
        
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/scrape")
async def manual_scrape(request: ScrapeRequest, background_tasks: BackgroundTasks):
    """Manually trigger scraping process"""
    try:
        background_tasks.add_task(
            run_manual_scrape, 
            request.max_articles_per_source, 
            request.sources
        )
        return {
            "message": "Scraping started",
            "max_articles_per_source": request.max_articles_per_source,
            "timestamp": datetime.now()
        }
    except Exception as e:
        logger.error(f"Error starting manual scrape: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def run_manual_scrape(max_articles: int, sources: Optional[List[str]] = None):
    """Run manual scraping task"""
    try:
        logger.info(f"Manual scraping started with max_articles={max_articles}")
        
        if sources:
            # Filter scraper sources based on request
            original_sources = web_scraper.news_sources
            web_scraper.news_sources = [s for s in original_sources if s.name in sources]
        
        articles = web_scraper.scrape_all_sources(max_articles_per_source=max_articles)
        
        saved_count = 0
        for article in articles:
            logger.info(f"Processing article: {article['url']}")
            article_id = db_manager.article_exists(article['url'])
            logger.info(f"Article exists check result: {article_id}")
            if not article_id:
                article_id = db_manager.save_article(
                    title=article['title'],
                    url=article['url'],
                    content=article['content'],
                    published_date=article['published_date'],
                    category=article['category'],
                    location=article['location']
                )
                if article_id:
                    saved_count += 1
        
        logger.info(f"Manual scraping completed. Saved {saved_count} articles")
        
        # Restore original sources if filtered
        if sources:
            web_scraper.news_sources = original_sources
            
    except Exception as e:
        logger.error(f"Error in manual scraping: {e}")

@app.post("/analyze")
async def manual_analyze(request: AnalysisRequest, background_tasks: BackgroundTasks):
    """Manually trigger analysis process"""
    try:
        background_tasks.add_task(
            run_manual_analysis, 
            request.article_ids, 
            request.limit
        )
        return {
            "message": "Analysis started",
            "article_ids": request.article_ids,
            "limit": request.limit,
            "timestamp": datetime.now()
        }
    except Exception as e:
        logger.error(f"Error starting manual analysis: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def run_manual_analysis(article_ids: Optional[List[int]] = None, limit: int = 10):
    """Run manual analysis task"""
    try:
        logger.info(f"Manual analysis started with limit={limit}")
        
        if article_ids:
            # Analyze specific articles
            connection = db_manager.create_connection()
            cursor = connection.cursor()
            
            placeholders = ','.join(['%s'] * len(article_ids))
            query = f"""
                SELECT id, title, content, url, published_date 
                FROM news_articles 
                WHERE id IN ({placeholders})
            """
            cursor.execute(query, article_ids)
            articles = cursor.fetchall()
            
            cursor.close()
            connection.close()
        else:
            # Analyze unanalyzed articles
            articles = db_manager.get_unanalyzed_articles(limit=limit)
        
        for article in articles:
            article_id, title, content, url, published_date = article
            
            # Perform comprehensive analysis
            sentiment_result = ai_processor.analyze_sentiment(content)
            credibility_score = ai_processor.assess_credibility(title, content, url)
            bias_result = ai_processor.detect_bias(content)
            fact_check_result = ai_processor.fact_check_indicators(content)
            summary = ai_processor.generate_summary(content)
            keywords = ai_processor.extract_keywords(title + " " + content)
            topics = ai_processor.classify_topic(title, content)
            
            # Save analysis results
            db_manager.save_analysis(
                article_id=article_id,
                sentiment_score=sentiment_result['sentiment_score'],
                credibility_score=credibility_score,
                bias_score=bias_result['bias_score'],
                fact_check_status=fact_check_result['status'],
                summary=summary,
                keywords=json.dumps(keywords),
                topics=json.dumps(topics)
            )
        
        logger.info(f"Manual analysis completed for {len(articles)} articles")
        
    except Exception as e:
        logger.error(f"Error in manual analysis: {e}")

@app.get("/articles", response_model=List[ArticleResponse])
async def get_articles(
    limit: int = Query(20, ge=1, le=100),
    category: Optional[str] = None,
    location: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None
):
    """Get articles with optional filtering"""
    try:
        connection = db_manager.create_connection()
        if not connection:
            raise HTTPException(status_code=500, detail="Database connection failed")
        
        cursor = connection.cursor()
        
        # Build query with filters
        query = "SELECT id, title, url, content, published_date, category, location, scraped_date FROM news_articles WHERE 1=1"
        params = []
        
        if category:
            query += " AND category = %s"
            params.append(category)
        
        if location:
            query += " AND location = %s"
            params.append(location)
        
        if start_date:
            query += " AND published_date >= %s"
            params.append(start_date)
        
        if end_date:
            query += " AND published_date <= %s"
            params.append(end_date)
        
        query += " ORDER BY published_date DESC LIMIT %s"
        params.append(limit)
        
        cursor.execute(query, params)
        articles = cursor.fetchall()
        
        cursor.close()
        connection.close()
        
        return [
            ArticleResponse(
                id=article[0],
                title=article[1],
                url=article[2],
                content=article[3][:500] + "..." if len(article[3]) > 500 else article[3],
                published_date=article[4],
                category=article[5],
                location=article[6],
                scraped_date=article[7]
            )
            for article in articles
        ]
        
    except Exception as e:
        logger.error(f"Error getting articles: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/articles/{article_id}", response_model=ArticleResponse)
async def get_article(article_id: int):
    """Get specific article by ID"""
    try:
        connection = db_manager.create_connection()
        if not connection:
            raise HTTPException(status_code=500, detail="Database connection failed")
        
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, title, url, content, published_date, category, location, scraped_date 
            FROM news_articles WHERE id = %s
        """, (article_id,))
        
        article = cursor.fetchone()
        cursor.close()
        connection.close()
        
        if not article:
            raise HTTPException(status_code=404, detail="Article not found")
        
        return ArticleResponse(
            id=article[0],
            title=article[1],
            url=article[2],
            content=article[3],
            published_date=article[4],
            category=article[5],
            location=article[6],
            scraped_date=article[7]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting article {article_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/articles/{article_id}/analysis", response_model=AnalysisResponse)
async def get_article_analysis(article_id: int):
    """Get analysis for specific article"""
    try:
        connection = db_manager.create_connection()
        if not connection:
            raise HTTPException(status_code=500, detail="Database connection failed")
        
        cursor = connection.cursor()
        cursor.execute("""
            SELECT article_id, sentiment_score, credibility_score, bias_score, 
                   fact_check_status, summary, keywords, topics, analysis_date
            FROM article_analysis WHERE article_id = %s
        """, (article_id,))
        
        analysis = cursor.fetchone()
        cursor.close()
        connection.close()
        
        if not analysis:
            raise HTTPException(status_code=404, detail="Analysis not found")
        
        return AnalysisResponse(
            article_id=analysis[0],
            sentiment_score=analysis[1],
            credibility_score=analysis[2],
            bias_score=analysis[3],
            fact_check_status=analysis[4],
            summary=analysis[5],
            keywords=json.loads(analysis[6]) if analysis[6] else [],
            topics=json.loads(analysis[7]) if analysis[7] else [],
            analysis_date=analysis[8]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting analysis for article {article_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/blog", response_model=List[PublishedContentResponse])
async def get_published_content(limit: int = Query(20, ge=1, le=100)):
    """Get published blog content"""
    try:
        connection = db_manager.create_connection()
        if not connection:
            raise HTTPException(status_code=500, detail="Database connection failed")
        
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, article_id, blog_title, seo_keywords, meta_description, 
                   published_url, publish_date, views, engagement_score
            FROM published_content 
            ORDER BY publish_date DESC 
            LIMIT %s
        """, (limit,))
        
        content = cursor.fetchall()
        cursor.close()
        connection.close()
        
        return [
            PublishedContentResponse(
                id=item[0],
                article_id=item[1],
                blog_title=item[2],
                seo_keywords=item[3],
                meta_description=item[4],
                published_url=item[5],
                publish_date=item[6],
                views=item[7],
                engagement_score=item[8]
            )
            for item in content
        ]
        
    except Exception as e:
        logger.error(f"Error getting published content: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/blog/article/{article_id}", response_class=HTMLResponse)
async def get_published_article(article_id: int):
    """Get published article as HTML"""
    try:
        connection = db_manager.create_connection()
        if not connection:
            raise HTTPException(status_code=500, detail="Database connection failed")
        
        cursor = connection.cursor()
        
        # Update view count and fetch the new count
        cursor.execute("UPDATE published_content SET views = views + 1 WHERE article_id = %s", (article_id,))
        connection.commit()

        cursor.execute("SELECT views FROM published_content WHERE article_id = %s", (article_id,))
        new_views = cursor.fetchone()[0]

        # Calculate and update engagement score (simple example: 1% of views)
        new_engagement_score = new_views * 0.01
        cursor.execute("UPDATE published_content SET engagement_score = %s WHERE article_id = %s", (new_engagement_score, article_id,))
        connection.commit()
        
        # Fetch the published content details
        cursor.execute("""
            SELECT pc.blog_title, pc.blog_content, pc.meta_description, pc.seo_keywords,
                   na.published_date, na.category, na.location
            FROM published_content pc
            JOIN news_articles na ON pc.article_id = na.id
            WHERE pc.article_id = %s
        """, (article_id,))
        
        content = cursor.fetchone()
        
        cursor.close()
        connection.close()
        
        if not content:
            raise HTTPException(status_code=404, detail="Published article not found")
        
        blog_title, blog_content, meta_description, seo_keywords, published_date, category, location = content
        
        html_content = f"""
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>{blog_title}</title>
            <meta name="description" content="{meta_description}">
            <meta name="keywords" content="{seo_keywords}">
            <meta property="og:title" content="{blog_title}">
            <meta property="og:description" content="{meta_description}">
            <style>
                body {{ font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }}
                .meta {{ color: #666; margin-bottom: 20px; }}
                .content {{ line-height: 1.6; }}
                .tags {{ margin-top: 30px; }}
            </style>
        </head>
        <body>
            <div class="meta">
                <strong>Published:</strong> {published_date} | 
                <strong>Category:</strong> {category} | 
                <strong>Location:</strong> {location}
            </div>
            <div class="content">
                {blog_content}
            </div>
            <div class="tags">
                <strong>Tags:</strong> {seo_keywords}
            </div>
        </body>
        </html>
        """
        
        return HTMLResponse(content=html_content)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting published article {article_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )