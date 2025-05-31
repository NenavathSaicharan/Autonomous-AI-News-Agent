import requests
import json
import re
import logging
from typing import Dict, List, Tuple
from textblob import TextBlob
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from collections import Counter
from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
import torch

# Download required NLTK data
try:
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)
    nltk.download('vader_lexicon', quiet=True)
except:
    pass

class MultiLLMProcessor:
    """Handles multiple LLM models for different AI tasks"""
    
    def __init__(self):
        self.setup_models()
        self.stop_words = set(stopwords.words('english'))
    
    def setup_models(self):
        """Initialize different AI models"""
        try:
            # Sentiment Analysis Model (Local)
            self.sentiment_pipeline = pipeline(
                "sentiment-analysis", 
                model="cardiffnlp/twitter-roberta-base-sentiment-latest",
                device=0 if torch.cuda.is_available() else -1
            )
            
            # Text Classification Model (Local)
            self.classification_pipeline = pipeline(
                "text-classification",
                model="facebook/bart-large-mnli",
                device=0 if torch.cuda.is_available() else -1
            )
            
            # Summarization Model (Local)
            self.summarization_pipeline = pipeline(
                "summarization",
                model="facebook/bart-large-cnn",
                max_length=130,
                min_length=30,
                device=0 if torch.cuda.is_available() else -1
            )
            
            logging.info("AI models initialized successfully")
            
        except Exception as e:
            logging.error(f"Error initializing models: {e}")
            self.sentiment_pipeline = None
            self.classification_pipeline = None
            self.summarization_pipeline = None
    
    def analyze_sentiment(self, text: str) -> Dict:
        """Analyze sentiment using multiple approaches"""
        try:
            # Using TextBlob (simple approach)
            blob = TextBlob(text)
            textblob_sentiment = blob.sentiment.polarity
            
            # Using Transformers (more accurate)
            if self.sentiment_pipeline:
                transformer_result = self.sentiment_pipeline(text[:512])  # Limit text length
                transformer_score = transformer_result[0]['score']
                transformer_label = transformer_result[0]['label']
                
                # Convert to unified scale (-1 to 1)
                if transformer_label.upper() == 'NEGATIVE':
                    transformer_sentiment = -transformer_score
                elif transformer_label.upper() == 'POSITIVE':
                    transformer_sentiment = transformer_score
                else:
                    transformer_sentiment = 0
            else:
                transformer_sentiment = textblob_sentiment
            
            # Combine scores
            final_sentiment = (textblob_sentiment + transformer_sentiment) / 2
            
            return {
                'sentiment_score': final_sentiment,
                'textblob_score': textblob_sentiment,
                'transformer_score': transformer_sentiment,
                'classification': self._classify_sentiment(final_sentiment)
            }
            
        except Exception as e:
            logging.error(f"Error in sentiment analysis: {e}")
            return {'sentiment_score': 0, 'classification': 'neutral'}
    
    def _classify_sentiment(self, score: float) -> str:
        """Classify sentiment score into categories"""
        if score > 0.3:
            return 'positive'
        elif score < -0.3:
            return 'negative'
        else:
            return 'neutral'
    
    def assess_credibility(self, title: str, content: str, url: str) -> float:
        """Assess article credibility using multiple factors"""
        try:
            credibility_score = 0.5  # Base score
            
            # Check source reliability (basic URL analysis)
            reliable_domains = ['bbc.com', 'reuters.com', 'ap.org', 'indianexpress.com', 
                              'thehindu.com', 'ndtv.com', 'timesof india.indiatimes.com']
            
            for domain in reliable_domains:
                if domain in url.lower():
                    credibility_score += 0.3
                    break
            
            # Content quality checks
            if len(content) > 500:  # Substantial content
                credibility_score += 0.1
            
            if self._has_proper_structure(content):
                credibility_score += 0.1
            
            # Check for sensationalism in title
            sensational_words = ['shocking', 'unbelievable', 'amazing', 'incredible', 'must see']
            if not any(word in title.lower() for word in sensational_words):
                credibility_score += 0.1
            
            # Check for quotes and sources
            if '"' in content or 'said' in content.lower():
                credibility_score += 0.1
            
            return min(1.0, credibility_score)
            
        except Exception as e:
            logging.error(f"Error in credibility assessment: {e}")
            return 0.5
    
    def _has_proper_structure(self, content: str) -> bool:
        """Check if content has proper news structure"""
        paragraphs = content.split('\n')
        return len(paragraphs) >= 3 and len(content) > 200
    
    def detect_bias(self, content: str) -> Dict:
        """Detect potential bias in content"""
        try:
            # Political bias indicators
            left_indicators = ['progressive', 'social justice', 'inequality', 'climate change']
            right_indicators = ['traditional values', 'free market', 'national security']
            
            left_count = sum(1 for word in left_indicators if word in content.lower())
            right_count = sum(1 for word in right_indicators if word in content.lower())
            
            # Calculate bias score (-1 to 1, where -1 is left-leaning, 1 is right-leaning)
            total_indicators = left_count + right_count
            if total_indicators > 0:
                bias_score = (right_count - left_count) / total_indicators
            else:
                bias_score = 0
            
            # Emotional language detection
            emotional_words = ['outrageous', 'disgusting', 'horrible', 'amazing', 'fantastic']
            emotional_count = sum(1 for word in emotional_words if word in content.lower())
            emotional_ratio = emotional_count / len(content.split()) if content else 0
            
            return {
                'bias_score': bias_score,
                'emotional_ratio': emotional_ratio,
                'bias_classification': self._classify_bias(bias_score)
            }
            
        except Exception as e:
            logging.error(f"Error in bias detection: {e}")
            return {'bias_score': 0, 'emotional_ratio': 0, 'bias_classification': 'neutral'}
    
    def _classify_bias(self, score: float) -> str:
        """Classify bias score"""
        if score > 0.3:
            return 'right-leaning'
        elif score < -0.3:
            return 'left-leaning'
        else:
            return 'neutral'
    
    def fact_check_indicators(self, content: str) -> Dict:
        """Check for fact-checking indicators"""
        try:
            # Look for verifiable information
            has_dates = bool(re.search(r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b', content))
            has_numbers = bool(re.search(r'\b\d+%?\b', content))
            has_quotes = '"' in content
            has_sources = any(word in content.lower() for word in ['according to', 'source', 'report'])
            
            # Red flags for misinformation
            red_flags = ['allegedly', 'reportedly', 'unconfirmed', 'rumor', 'claims without evidence']
            red_flag_count = sum(1 for flag in red_flags if flag in content.lower())
            
            # Calculate fact-check score
            positive_indicators = sum([has_dates, has_numbers, has_quotes, has_sources])
            fact_check_score = (positive_indicators - red_flag_count) / 4
            fact_check_score = max(0, min(1, fact_check_score))
            
            status = 'verified' if fact_check_score > 0.7 else 'needs_review' if fact_check_score > 0.3 else 'questionable'
            
            return {
                'fact_check_score': fact_check_score,
                'status': status,
                'indicators': {
                    'has_dates': has_dates,
                    'has_numbers': has_numbers,
                    'has_quotes': has_quotes,
                    'has_sources': has_sources,
                    'red_flags': red_flag_count
                }
            }
            
        except Exception as e:
            logging.error(f"Error in fact-checking: {e}")
            return {'fact_check_score': 0.5, 'status': 'needs_review'}
    
    def generate_summary(self, content: str, max_length: int = 130) -> str:
        """Generate article summary using AI"""
        try:
            if self.summarization_pipeline and len(content) > 100:
                # Use transformer model for summarization
                summary = self.summarization_pipeline(content[:1024], 
                                                    max_length=max_length, 
                                                    min_length=30, 
                                                    do_sample=False)
                return summary[0]['summary_text']
            else:
                # Fallback: Extract first few sentences
                sentences = content.split('.')[:3]
                return '. '.join(sentences) + '.'
                
        except Exception as e:
            logging.error(f"Error in summarization: {e}")
            sentences = content.split('.')[:2]
            return '. '.join(sentences) + '.'
    
    def extract_keywords(self, text: str, max_keywords: int = 10) -> List[str]:
        """Extract keywords from text"""
        try:
            # Tokenize and clean
            tokens = word_tokenize(text.lower())
            tokens = [word for word in tokens if word.isalpha() and word not in self.stop_words]
            
            # Get most common words
            word_freq = Counter(tokens)
            keywords = [word for word, freq in word_freq.most_common(max_keywords)]
            
            return keywords
            
        except Exception as e:
            logging.error(f"Error in keyword extraction: {e}")
            return []
    
    def classify_topic(self, title: str, content: str) -> List[str]:
        """Classify article into topics/categories"""
        try:
            topics = []
            text = (title + " " + content).lower()
            
            # Define topic keywords
            topic_keywords = {
                'politics': ['government', 'minister', 'election', 'parliament', 'policy', 'political'],
                'crime': ['police', 'arrest', 'crime', 'murder', 'theft', 'investigation'],
                'sports': ['cricket', 'football', 'match', 'player', 'team', 'tournament'],
                'technology': ['tech', 'software', 'internet', 'digital', 'ai', 'computer'],
                'health': ['health', 'medical', 'hospital', 'doctor', 'disease', 'treatment'],
                'economy': ['economic', 'business', 'market', 'finance', 'money', 'trade'],
                'education': ['school', 'university', 'student', 'education', 'exam', 'academic'],
                'entertainment': ['movie', 'actor', 'film', 'celebrity', 'music', 'show']
            }
            
            for topic, keywords in topic_keywords.items():
                if any(keyword in text for keyword in keywords):
                    topics.append(topic)
            
            return topics if topics else ['general']
            
        except Exception as e:
            logging.error(f"Error in topic classification: {e}")
            return ['general']
    
    def generate_seo_content(self, title: str, content: str, summary: str, keywords: List[str]) -> Dict:
        """Generate SEO-optimized content"""
        try:
            # Generate SEO title
            seo_title = self._optimize_title(title, keywords)
            
            # Generate meta description
            meta_description = summary[:155] + "..." if len(summary) > 155 else summary
            
            # Generate blog content with SEO optimization
            blog_content = self._create_blog_content(title, content, summary, keywords)
            
            return {
                'seo_title': seo_title,
                'meta_description': meta_description,
                'blog_content': blog_content,
                'seo_keywords': ', '.join(keywords[:5])
            }
            
        except Exception as e:
            logging.error(f"Error in SEO content generation: {e}")
            return {
                'seo_title': title,
                'meta_description': summary,
                'blog_content': content,
                'seo_keywords': ', '.join(keywords[:5]) if keywords else ''
            }
    
    def _optimize_title(self, title: str, keywords: List[str]) -> str:
        """Optimize title for SEO"""
        if keywords:
            primary_keyword = keywords[0]
            if primary_keyword.lower() not in title.lower():
                return f"{title} - {primary_keyword.title()}"
        return title
    
    def _create_blog_content(self, title: str, content: str, summary: str, keywords: List[str]) -> str:
        """Create SEO-optimized blog content"""
        blog_content = f"""
<article>
    <header>
        <h1>{title}</h1>
        <div class="article-meta">
            <span class="keywords">Keywords: {', '.join(keywords[:5])}</span>
        </div>
    </header>
    
    <section class="summary">
        <h2>Summary</h2>
        <p><strong>{summary}</strong></p>
    </section>
    
    <section class="main-content">
        <h2>Full Report</h2>
        {self._format_content_with_seo(content, keywords)}
    </section>
    
    <footer>
        <div class="tags">
            <strong>Related Topics:</strong> {', '.join(keywords)}
        </div>
    </footer>
</article>
        """
        return blog_content.strip()
    
    def _format_content_with_seo(self, content: str, keywords: List[str]) -> str:
        """Format content with SEO enhancements"""
        paragraphs = content.split('\n')
        formatted_paragraphs = []
        
        for i, paragraph in enumerate(paragraphs):
            if paragraph.strip():
                # Add keywords naturally in first few paragraphs
                if i < 2 and keywords:
                    for keyword in keywords[:2]:
                        if keyword.lower() not in paragraph.lower():
                            paragraph = paragraph + f" This development highlights the importance of {keyword}."
                            break
                
                formatted_paragraphs.append(f"<p>{paragraph.strip()}</p>")
        
        return '\n'.join(formatted_paragraphs)