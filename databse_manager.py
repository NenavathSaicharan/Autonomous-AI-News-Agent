import mysql.connector
from mysql.connector import Error
import datetime
import logging

class DatabaseManager:
    """Handles all database operations for news articles and analysis"""
    
    def __init__(self, host='localhost', user='root', password='12345', database='News_AI'):
        self.host = host
        self.user = user
        self.password = password
        self.database = database
        self.setup_database()
    
    def create_connection(self):
        """Create database connection"""
        try:
            connection = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database
            )
            if connection.is_connected():
                logging.info("Connected to MySQL")
            return connection
        except Error as e:
            logging.error(f"Error connecting to MySQL: {e}")
            return None
    
    def setup_database(self):
        """Create database and tables if they don't exist"""
        try:
            # Connect without specifying database first
            connection = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password
            )
            cursor = connection.cursor()
            
            # Create database if not exists
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {self.database}")
            cursor.execute(f"USE {self.database}")
            
            # Create main news table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS news_articles (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    title VARCHAR(500) NOT NULL,
                    url VARCHAR(500) UNIQUE NOT NULL,
                    content TEXT,
                    published_date DATETIME,
                    scraped_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                    category VARCHAR(100),
                    location VARCHAR(100),
                    INDEX idx_date (published_date),
                    INDEX idx_category (category),
                    INDEX idx_location (location)
                )
            """)
            
            # Create AI analysis table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS article_analysis (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    article_id INT,
                    sentiment_score FLOAT, 
                    credibility_score FLOAT,
                    bias_score FLOAT,
                    fact_check_status VARCHAR(50),
                    summary TEXT,
                    keywords TEXT,
                    topics TEXT,
                    analysis_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (article_id) REFERENCES news_articles(id) ON DELETE CASCADE
                )
            """)
            
            # Create published content table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS published_content (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    article_id INT,
                    blog_title VARCHAR(500),
                    blog_content TEXT,
                    seo_keywords TEXT,
                    meta_description TEXT,
                    published_url VARCHAR(500),
                    publish_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                    views INT DEFAULT 0,
                    engagement_score FLOAT DEFAULT 0,
                    FOREIGN KEY (article_id) REFERENCES news_articles(id) ON DELETE CASCADE
                )
            """)
            
            connection.commit()
            logging.info("Database and tables created successfully")
            
        except Error as e:
            logging.error(f"Error setting up database: {e}")
        finally:
            if connection.is_connected():
                cursor.close()
                connection.close()
    
    def save_article(self, title, url, content, published_date, category=None, location=None):
        """Save article to database"""
        connection = self.create_connection()
        if connection:
            try:
                cursor = connection.cursor()
                insert_query = """
                    INSERT INTO news_articles (title, url, content, published_date, category, location) 
                    VALUES (%s, %s, %s, %s, %s, %s)
                """
                cursor.execute(insert_query, (title, url, content, published_date, category, location))
                connection.commit()
                article_id = cursor.lastrowid
                logging.info(f"Saved article: {title}")
                return article_id
            except Error as e:
                logging.error(f"Error saving article: {e}")
                return None
            finally:
                cursor.close()
                connection.close()
        return None
    
    def article_exists(self, url):
        """Check if article already exists"""
        connection = self.create_connection()
        if connection:
            try:
                cursor = connection.cursor()
                query = "SELECT id FROM news_articles WHERE url = %s"
                cursor.execute(query, (url,))
                result = cursor.fetchone()
                return result[0] if result else None
            except Error as e:
                logging.error(f"Error checking article existence: {e}")
            finally:
                cursor.close()
                connection.close()
        return None
    
    def save_analysis(self, article_id, sentiment_score, credibility_score, bias_score, 
                     fact_check_status, summary, keywords, topics):
        """Save AI analysis results"""
        connection = self.create_connection()
        if connection:
            try:
                cursor = connection.cursor()
                insert_query = """
                    INSERT INTO article_analysis 
                    (article_id, sentiment_score, credibility_score, bias_score, 
                     fact_check_status, summary, keywords, topics) 
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """
                cursor.execute(insert_query, (article_id, sentiment_score, credibility_score, 
                                            bias_score, fact_check_status, summary, keywords, topics))
                connection.commit()
                logging.info(f"Saved analysis for article ID: {article_id}")
            except Error as e:
                logging.error(f"Error saving analysis: {e}")
            finally:
                cursor.close()
                connection.close()
    
    def save_published_content(self, article_id, blog_title, blog_content, seo_keywords, 
                              meta_description, published_url):
        """Save published blog content"""
        connection = self.create_connection()
        if connection:
            try:
                cursor = connection.cursor()
                insert_query = """
                    INSERT INTO published_content 
                    (article_id, blog_title, blog_content, seo_keywords, meta_description, published_url) 
                    VALUES (%s, %s, %s, %s, %s, %s)
                """
                cursor.execute(insert_query, (article_id, blog_title, blog_content, 
                                            seo_keywords, meta_description, published_url))
                connection.commit()
                logging.info(f"Saved published content for article ID: {article_id}")
            except Error as e:
                logging.error(f"Error saving published content: {e}")
            finally:
                cursor.close()
                connection.close()
    
    def get_unanalyzed_articles(self, limit=10):
        """Get articles that haven't been analyzed yet"""
        connection = self.create_connection()
        if connection:
            try:
                cursor = connection.cursor()
                query = """
                    SELECT na.id, na.title, na.content, na.url, na.published_date 
                    FROM news_articles na 
                    LEFT JOIN article_analysis aa ON na.id = aa.article_id 
                    WHERE aa.id IS NULL 
                    ORDER BY na.published_date DESC 
                    LIMIT %s
                """
                cursor.execute(query, (limit,))
                return cursor.fetchall()
            except Error as e:
                logging.error(f"Error getting unanalyzed articles: {e}")
            finally:
                cursor.close()
                connection.close()
        return []
    
    def get_analyzed_unpublished_articles(self, limit=5):
        """Get analyzed articles that haven't been published yet"""
        connection = self.create_connection()
        if connection:
            try:
                cursor = connection.cursor()
                query = """
                    SELECT na.id, na.title, na.content, aa.summary, aa.keywords, aa.credibility_score
                    FROM news_articles na 
                    JOIN article_analysis aa ON na.id = aa.article_id 
                    LEFT JOIN published_content pc ON na.id = pc.article_id 
                    WHERE pc.id IS NULL AND aa.credibility_score > 0.7
                    ORDER BY na.published_date DESC 
                    LIMIT %s
                """
                cursor.execute(query, (limit,))
                return cursor.fetchall()
            except Error as e:
                logging.error(f"Error getting unpublished articles: {e}")
            finally:
                cursor.close()
                connection.close()
        return []