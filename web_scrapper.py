from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import requests
from bs4 import BeautifulSoup
import datetime
import time
import logging
import re
from typing import List, Dict, Optional
import random
from urllib.parse import urljoin, urlparse

class NewsSource:
    """Represents a news source configuration"""
    def __init__(self, name: str, base_url: str, article_selector: str, 
                 title_selector: str, date_selector: str, content_selector: str,
                 date_format: str = None, requires_js: bool = False):
        self.name = name
        self.base_url = base_url
        self.article_selector = article_selector
        self.title_selector = title_selector
        self.date_selector = date_selector
        self.content_selector = content_selector
        self.date_format = date_format
        self.requires_js = requires_js

class AdvancedWebScraper:
    """Enhanced web scraper for multiple news sources"""
    
    def __init__(self, chromedriver_path: str = None):
        self.chromedriver_path = chromedriver_path
        self.driver = None
        self.session = requests.Session()
        self.setup_session()
        self.news_sources = self.configure_news_sources()
        
    def setup_session(self):
        """Setup requests session with headers"""
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
    
    def configure_news_sources(self) -> List[NewsSource]:
        """Configure multiple news sources"""
        return [
            NewsSource(
                name="Indian Express",
                base_url="https://indianexpress.com/section/india/",
                article_selector=".articles",
                title_selector=".title",
                date_selector=".date",
                content_selector="//div[@id='pcl-full-content']//p",
                date_format="%B %d, %Y %H:%M IST",
                requires_js=True
            )
        ]
    
    def setup_driver(self):
        """Setup Selenium WebDriver with optimized options"""
        try:
            options = Options()
            options.add_argument('--headless')  # Run in background
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-gpu')
            options.add_argument('--disable-extensions')
            options.add_argument('--disable-images')  # Don't load images for speed
            options.add_argument('--disable-javascript')  # Disable JS when not needed
            options.add_argument(f'--user-agent={self.session.headers["User-Agent"]}')
            
            if self.chromedriver_path:
                service = Service(self.chromedriver_path)
                self.driver = webdriver.Chrome(service=service, options=options)
            else:
                self.driver = webdriver.Chrome(options=options)
                
            self.driver.implicitly_wait(10)
            logging.info("WebDriver initialized successfully")
            
        except Exception as e:
            logging.error(f"Error setting up WebDriver: {e}")
            self.driver = None
    
    def scrape_with_requests(self, source: NewsSource, max_articles: int = 50) -> List[Dict]:
        """Scrape using requests (faster for non-JS sites)"""
        articles = []
        try:
            response = self.session.get(source.base_url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            article_elements = soup.select(source.article_selector)[:max_articles]
            
            for element in article_elements:
                try:
                    article_data = self.extract_article_data_bs4(element, source)
                    if article_data:
                        articles.append(article_data)
                except Exception as e:
                    logging.error(f"Error extracting article from {source.name}: {e}")
                    continue
            
            logging.info(f"Scraped {len(articles)} articles from {source.name} using requests")
            
        except Exception as e:
            logging.error(f"Error scraping {source.name} with requests: {e}")
            
        return articles
    
    def scrape_with_selenium(self, source: NewsSource, max_articles: int = None) -> List[Dict]:
        """Scrape using Selenium (for JS-heavy sites)"""
        articles = []
        if not self.driver:
            self.setup_driver()
            
        if not self.driver:
            return articles
            
        try:
            self.driver.get(source.base_url)
            page = 1
            max_pages = 3  # Limit to 3 pages
            
            while page <= max_pages:  # Continue until we reach 3 pages
                # Wait for articles to load
                WebDriverWait(self.driver, 15).until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, source.article_selector))
                )
                
                # Scroll to the bottom of the page gradually
                last_height = self.driver.execute_script("return document.body.scrollHeight")
                while True:
                    # Scroll down gradually
                    for i in range(10):
                        self.driver.execute_script(f"window.scrollTo(0, {(i+1) * last_height/10});")
                        time.sleep(0.5)  # Small delay between scrolls
                    
                    # Wait for new content to load
                    time.sleep(2)
                    
                    # Calculate new scroll height
                    new_height = self.driver.execute_script("return document.body.scrollHeight")
                    
                    # Break if no more scrolling possible
                    if new_height == last_height:
                        break
                    last_height = new_height
                
                # Get all articles from current page
                article_elements = self.driver.find_elements(By.CSS_SELECTOR, source.article_selector)
                
                for i, element in enumerate(article_elements):
                    try:
                        article_data = self.extract_article_data_selenium(element, source, i)
                        if article_data:
                            articles.append(article_data)
                            time.sleep(random.uniform(1, 3))  # Random delay to avoid detection
                    except Exception as e:
                        logging.error(f"Error extracting article {i} from {source.name}: {e}")
                        continue
                
                # Try to go to next page if we haven't reached the page limit
                if page < max_pages:
                    try:
                        # Try different selectors for the next button
                        next_button = None
                        selectors = [
                            (By.CLASS_NAME, "next.page-numbers"),
                            (By.CSS_SELECTOR, "a.next.page-numbers"),
                            (By.XPATH, "//a[contains(@class, 'next')]"),
                            (By.XPATH, "//a[contains(text(), 'Next')]")
                        ]
                        
                        for by, selector in selectors:
                            try:
                                next_button = WebDriverWait(self.driver, 5).until(
                                    EC.element_to_be_clickable((by, selector))
                                )
                                if next_button:
                                    break
                            except:
                                continue
                        
                        if next_button:
                            # Scroll to next button
                            self.driver.execute_script(
                                "arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", 
                                next_button
                            )
                            time.sleep(2)  # Wait for scroll to complete
                            
                            # Click using JavaScript
                            self.driver.execute_script("arguments[0].click();", next_button)
                            
                            # Wait for new page to load
                            WebDriverWait(self.driver, 15).until(
                                EC.presence_of_element_located((By.CSS_SELECTOR, source.article_selector))
                            )
                            time.sleep(5)  # Additional wait for dynamic content
                            page += 1
                            logging.info(f"Successfully moved to page {page}")
                        else:
                            logging.info("Next button not found with any selector")
                            break
                            
                    except Exception as e:
                        logging.error(f"Error navigating to next page: {e}")
                        break
                else:
                    logging.info(f"Reached maximum page limit of {max_pages}")
                    break
            
            logging.info(f"Scraped {len(articles)} articles from {source.name} using Selenium across {page} pages")
            
        except Exception as e:
            logging.error(f"Error scraping {source.name} with Selenium: {e}")
            
        return articles
    
    def extract_article_data_bs4(self, element, source: NewsSource) -> Optional[Dict]:
        """Extract article data using BeautifulSoup"""
        try:
            title_elem = element.select_one(source.title_selector)
            title = title_elem.get_text(strip=True) if title_elem else ""
            
            # Get URL
            link_elem = element.find('a')
            url = ""
            if link_elem and link_elem.get('href'):
                url = urljoin(source.base_url, link_elem['href'])
            
            # Get date
            date_elem = element.select_one(source.date_selector)
            date_text = date_elem.get_text(strip=True) if date_elem else ""
            published_date = self.parse_date(date_text, source.date_format)
            
            if not title or not url:
                return None
            
            # Get full article content
            content = self.get_article_content_requests(url, source)
            
            return {
                'title': title,
                'url': url,
                'content': content,
                'published_date': published_date,
                'source': source.name,
                'category': self.classify_category(title, content),
                'location': self.extract_location(title, content)
            }
            
        except Exception as e:
            logging.error(f"Error extracting article data: {e}")
            return None
    
    def extract_article_data_selenium(self, element, source: NewsSource, index: int) -> Optional[Dict]:
        """Extract article data using Selenium"""
        try:
            title_elem = element.find_element(By.CSS_SELECTOR, source.title_selector)
            title = title_elem.text.strip()
            
            # Get URL
            link_elem = element.find_element(By.TAG_NAME, "a")
            url = link_elem.get_attribute("href")
            
            # Get date
            try:
                date_elem = element.find_element(By.CSS_SELECTOR, source.date_selector)
                date_text = date_elem.text.strip()
                published_date = self.parse_date(date_text, source.date_format)
            except NoSuchElementException:
                published_date = datetime.datetime.now()
            
            if not title or not url:
                return None
            
            # Check if article is recent (within 3 days)
            if published_date:
                days_old = (datetime.datetime.now() - published_date).days
                if days_old > 3:
                    return None
            
            # Get full article content
            content = self.get_article_content_selenium(url, source)
            
            return {
                'title': title,
                'url': url,
                'content': content,
                'published_date': published_date,
                'source': source.name,
                'category': self.classify_category(title, content),
                'location': self.extract_location(title, content)
            }
            
        except Exception as e:
            logging.error(f"Error extracting article data: {e}")
            return None
    
    def get_article_content_requests(self, url: str, source: NewsSource) -> str:
        """Get full article content using requests"""
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Try different content selectors
            content_selectors = [source.content_selector, '.article-content', '.story-content', 
                               '.post-content', 'article p', '.content p']
            
            content_paragraphs = []
            for selector in content_selectors:
                elements = soup.select(selector)
                if elements:
                    content_paragraphs = [elem.get_text(strip=True) for elem in elements if elem.get_text(strip=True)]
                    break
            
            return '\n'.join(content_paragraphs) if content_paragraphs else ""
            
        except Exception as e:
            logging.error(f"Error getting content from {url}: {e}")
            return ""
    
    def get_article_content_selenium(self, url: str, source: NewsSource) -> str:
        """Get full article content using Selenium"""
        try:
            # Open in new tab to avoid losing main page
            self.driver.execute_script(f"window.open('{url}');")
            self.driver.switch_to.window(self.driver.window_handles[-1])
            
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "p"))
            )
            
            # Try XPath selector first, then CSS selectors
            content_paragraphs = []
            try:
                if source.content_selector.startswith('//'):
                    elements = self.driver.find_elements(By.XPATH, source.content_selector)
                else:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, source.content_selector)
                
                content_paragraphs = [elem.text.strip() for elem in elements if elem.text.strip()]
            except:
                # Fallback to generic paragraph selector
                elements = self.driver.find_elements(By.TAG_NAME, "p")
                content_paragraphs = [elem.text.strip() for elem in elements if elem.text.strip()]
            
            # Close tab and return to main window
            self.driver.close()
            self.driver.switch_to.window(self.driver.window_handles[0])
            
            return '\n'.join(content_paragraphs) if content_paragraphs else ""
            
        except Exception as e:
            logging.error(f"Error getting content from {url}: {e}")
            # Ensure we return to main window
            if len(self.driver.window_handles) > 1:
                self.driver.close()
                self.driver.switch_to.window(self.driver.window_handles[0])
            return ""
    
    def parse_date(self, date_text: str, date_format: str = None) -> Optional[datetime.datetime]:
        """Parse date from various formats"""
        if not date_text:
            return datetime.datetime.now()
        
        # Common date formats
        date_formats = [
            "%B %d, %Y %H:%M IST",
            "%B %d, %Y",
            "%d %B %Y",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d",
            "%d/%m/%Y",
            "%m/%d/%Y"
        ]
        
        if date_format:
            date_formats.insert(0, date_format)
        
        # Clean date text
        date_text = re.sub(r'(Updated|Published|Posted):\s*', '', date_text, flags=re.IGNORECASE)
        date_text = date_text.strip()
        
        for fmt in date_formats:
            try:
                return datetime.datetime.strptime(date_text, fmt)
            except ValueError:
                continue
        
        # Try relative dates
        if 'ago' in date_text.lower():
            return self.parse_relative_date(date_text)
        
        logging.warning(f"Could not parse date: {date_text}")
        return datetime.datetime.now()
    
    def parse_relative_date(self, date_text: str) -> datetime.datetime:
        """Parse relative dates like '2 hours ago'"""
        now = datetime.datetime.now()
        
        if 'minute' in date_text:
            minutes = int(re.search(r'(\d+)', date_text).group(1))
            return now - datetime.timedelta(minutes=minutes)
        elif 'hour' in date_text:
            hours = int(re.search(r'(\d+)', date_text).group(1))
            return now - datetime.timedelta(hours=hours)
        elif 'day' in date_text:
            days = int(re.search(r'(\d+)', date_text).group(1))
            return now - datetime.timedelta(days=days)
        
        return now
    
    def classify_category(self, title: str, content: str) -> str:
        """Classify article category based on content"""
        text = (title + " " + content).lower()
        
        categories = {
            'politics': ['government', 'minister', 'parliament', 'election', 'political', 'policy'],
            'crime': ['police', 'arrest', 'murder', 'theft', 'crime', 'investigation', 'court'],
            'sports': ['cricket', 'football', 'match', 'player', 'tournament', 'game'],
            'technology': ['tech', 'software', 'internet', 'digital', 'ai', 'app'],
            'health': ['health', 'medical', 'hospital', 'doctor', 'disease', 'covid'],
            'economy': ['economic', 'business', 'market', 'rupee', 'trade', 'company'],
            'education': ['school', 'university', 'student', 'education', 'exam'],
            'entertainment': ['movie', 'actor', 'film', 'bollywood', 'celebrity']
        }
        
        for category, keywords in categories.items():
            if any(keyword in text for keyword in keywords):
                return category
        
        return 'general'
    
    def extract_location(self, title: str, content: str) -> str:
        """Extract location from article"""
        text = title + " " + content
        
        # Indian cities and states
        locations = [
            'Delhi', 'Mumbai', 'Bengaluru', 'Chennai', 'Kolkata', 'Hyderabad', 'Pune', 'Ahmedabad',
            'Uttar Pradesh', 'Maharashtra', 'Karnataka', 'Tamil Nadu', 'West Bengal', 'Gujarat',
            'Rajasthan', 'Punjab', 'Haryana', 'Bihar', 'Odisha', 'Kerala', 'Assam', 'Jharkhand',
            'Lucknow', 'Jaipur', 'Kanpur', 'Nagpur', 'Indore', 'Patna', 'Bhopal', 'Ludhiana'
        ]
        
        for location in locations:
            if location in text:
                return location
        
        return 'India'
    
    def scrape_all_sources(self, max_articles_per_source: int = 20) -> List[Dict]:
        """Scrape articles from all configured sources"""
        all_articles = []
        
        for source in self.news_sources:
            try:
                logging.info(f"Scraping {source.name}...")
                
                if source.requires_js:
                    articles = self.scrape_with_selenium(source, max_articles_per_source)
                else:
                    articles = self.scrape_with_requests(source, max_articles_per_source)
                
                all_articles.extend(articles)
                
                # Add delay between sources
                time.sleep(random.uniform(2, 5))
                
            except Exception as e:
                logging.error(f"Error scraping {source.name}: {e}")
                continue
        
        # Remove duplicates based on URL
        seen_urls = set()
        unique_articles = []
        for article in all_articles:
            if article['url'] not in seen_urls:
                seen_urls.add(article['url'])
                unique_articles.append(article)
        
        logging.info(f"Total unique articles scraped: {len(unique_articles)}")
        return unique_articles
    
    def close(self):
        """Clean up resources"""
        if self.driver:
            self.driver.quit()
        self.session.close()