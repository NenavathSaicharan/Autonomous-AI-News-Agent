// News AI Agent Frontend Script
// Main application logic and API interactions

class NewsAIAgent {
    constructor() {
        this.baseURL = window.location.origin;
        this.currentSection = 'dashboard';
        this.articles = [];
        this.blogPosts = [];
        this.statistics = {};
        this.charts = {};
        
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.loadInitialData();
        this.startPeriodicUpdates();
    }

    // Event Listeners Setup
    setupEventListeners() {
        // Navigation
        document.querySelectorAll('.nav-item').forEach(item => {
            item.addEventListener('click', (e) => {
                const section = e.currentTarget.dataset.section;
                this.switchSection(section);
            });
        });

        // Control Panel Buttons
        document.getElementById('manual-scrape')?.addEventListener('click', () => this.manualScrape());
        document.getElementById('manual-analyze')?.addEventListener('click', () => this.manualAnalyze());
        document.getElementById('view-statistics')?.addEventListener('click', () => this.switchSection('statistics'));
        document.getElementById('health-check')?.addEventListener('click', () => this.healthCheck());

        // Refresh Buttons
        document.getElementById('refresh-articles')?.addEventListener('click', () => this.loadArticles());
        document.getElementById('refresh-blog')?.addEventListener('click', () => this.loadBlogPosts());
        document.getElementById('refresh-stats')?.addEventListener('click', () => this.loadStatistics());
        document.getElementById('run-analysis')?.addEventListener('click', () => this.runAnalysis());

        // Filters
        document.getElementById('category-filter')?.addEventListener('change', (e) => {
            this.filterArticles(e.target.value);
        });

        // Modal
        document.getElementById('closeModal')?.addEventListener('click', () => this.closeModal());
        window.addEventListener('click', (e) => {
            if (e.target.id === 'analysisModal') {
                this.closeModal();
            }
        });
    }

    // API Methods
    async apiCall(endpoint, options = {}) {
        try {
            const response = await fetch(`${this.baseURL}${endpoint}`, {
                headers: {
                    'Content-Type': 'application/json',
                    ...options.headers
                },
                ...options
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const contentType = response.headers.get('content-type');
            if (contentType && contentType.includes('application/json')) {
                return await response.json();
            } else {
                return await response.text();
            }
        } catch (error) {
            console.error('API call failed:', error);
            this.showNotification(`API Error: ${error.message}`, 'error');
            throw error;
        }
    }

    // Load Initial Data
    async loadInitialData() {
        try {
            await Promise.all([
                this.loadStatistics(),
                this.loadArticles(),
                this.healthCheck()
            ]);
        } catch (error) {
            console.error('Failed to load initial data:', error);
        }
    }

    // Navigation
    switchSection(sectionName) {
        // Update navigation
        document.querySelectorAll('.nav-item').forEach(item => {
            item.classList.remove('active');
        });
        document.querySelector(`[data-section="${sectionName}"]`)?.classList.add('active');

        // Update content sections
        document.querySelectorAll('.content-section').forEach(section => {
            section.classList.remove('active');
        });
        document.getElementById(sectionName)?.classList.add('active');

        this.currentSection = sectionName;

        // Load section-specific data
        switch (sectionName) {
            case 'articles':
                this.loadArticles();
                break;
            case 'blog':
                this.loadBlogPosts();
                break;
            case 'statistics':
                this.loadStatistics();
                break;
            case 'analysis':
                this.loadAnalysis();
                break;
        }
    }

    // Statistics
    async loadStatistics() {
        try {
            const stats = await this.apiCall('/statistics');
            this.statistics = stats;
            this.updateDashboardStats(stats);
            if (this.currentSection === 'statistics') {
                this.renderCharts(stats);
            }
        } catch (error) {
            console.error('Failed to load statistics:', error);
        }
    }

    updateDashboardStats(stats) {
        document.getElementById('total-articles').textContent = stats.total_articles || 0;
        document.getElementById('analyzed-articles').textContent = stats.analyzed_articles || 0;
        document.getElementById('published-articles').textContent = stats.published_articles || 0;
        document.getElementById('avg-credibility').textContent = (stats.average_credibility || 0).toFixed(2);
    }

    renderCharts(stats) {
        // Sentiment Distribution Chart
        this.renderPieChart('sentiment-chart', 'Sentiment Distribution', stats.sentiment_distribution || {});
        
        // Category Distribution Chart
        this.renderPieChart('category-chart', 'Category Distribution', stats.category_distribution || {});
        
        // Recent Activity Chart
        this.renderLineChart('activity-chart', 'Recent Activity', stats.recent_activity || {});
    }

    renderPieChart(canvasId, title, data) {
        const ctx = document.getElementById(canvasId);
        if (!ctx) return;

        // Destroy existing chart
        if (this.charts[canvasId]) {
            this.charts[canvasId].destroy();
        }

        const labels = Object.keys(data);
        const values = Object.values(data);
        const colors = this.getChartColors(labels.length);

        this.charts[canvasId] = new Chart(ctx, {
            type: 'pie',
            data: {
                labels: labels,
                datasets: [{
                    data: values,
                    backgroundColor: colors,
                    borderColor: '#1e293b',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        labels: {
                            color: '#f8fafc'
                        }
                    }
                }
            }
        });
    }

    renderLineChart(canvasId, title, data) {
        const ctx = document.getElementById(canvasId);
        if (!ctx) return;

        // Destroy existing chart
        if (this.charts[canvasId]) {
            this.charts[canvasId].destroy();
        }

        const labels = Object.keys(data).sort();
        const values = labels.map(label => data[label]);

        this.charts[canvasId] = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Articles',
                    data: values,
                    borderColor: '#3b82f6',
                    backgroundColor: 'rgba(59, 130, 246, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            color: '#cbd5e1'
                        },
                        grid: {
                            color: '#334155'
                        }
                    },
                    x: {
                        ticks: {
                            color: '#cbd5e1'
                        },
                        grid: {
                            color: '#334155'
                        }
                    }
                },
                plugins: {
                    legend: {
                        labels: {
                            color: '#f8fafc'
                        }
                    }
                }
            }
        });
    }

    getChartColors(count) {
        const colors = [
            '#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6',
            '#06b6d4', '#84cc16', '#f97316', '#ec4899', '#6366f1'
        ];
        return colors.slice(0, count);
    }

    // Articles
    async loadArticles() {
        const container = document.getElementById('articles-container');
        const loading = document.getElementById('articles-loading');
        
        if (!container) return;

        loading.style.display = 'flex';
        container.innerHTML = '';

        try {
            const articles = await this.apiCall('/articles?limit=50');
            this.articles = articles;
            this.renderArticles(articles);
            this.populateCategoryFilter(articles);
        } catch (error) {
            container.innerHTML = '<div class="error">Failed to load articles</div>';
        } finally {
            loading.style.display = 'none';
        }
    }

    renderArticles(articles) {
        const container = document.getElementById('articles-container');
        if (!container) return;

        container.innerHTML = articles.map(article => `
            <div class="article-card" data-id="${article.id}">
                <div class="article-header">
                    <h3 class="article-title">${this.escapeHtml(article.title)}</h3>
                    <div class="article-meta">
                        <span><i class="fas fa-calendar"></i> ${this.formatDate(article.published_date)}</span>
                        <span><i class="fas fa-map-marker-alt"></i> ${article.location || 'Unknown'}</span>
                    </div>
                </div>
                <div class="article-content">
                    <p>${this.escapeHtml(article.content.substring(0, 200))}${article.content.length > 200 ? '...' : ''}</p>
                </div>
                <div class="article-footer">
                    <div class="article-tags">
                        <span class="tag">${article.category}</span>
                    </div>
                    <div class="article-actions">
                        <button class="btn-small btn-info" onclick="newsAI.viewArticle(${article.id})">
                            <i class="fas fa-eye"></i> View
                        </button>
                        <button class="btn-small btn-success" onclick="newsAI.analyzeArticle(${article.id})">
                            <i class="fas fa-brain"></i> Analyze
                        </button>
                    </div>
                </div>
            </div>
        `).join('');
    }

    populateCategoryFilter(articles) {
        const filter = document.getElementById('category-filter');
        if (!filter) return;

        const categories = [...new Set(articles.map(a => a.category))].filter(Boolean);
        
        filter.innerHTML = '<option value="">All Categories</option>' + 
            categories.map(cat => `<option value="${cat}">${cat}</option>`).join('');
    }

    filterArticles(category) {
        const filtered = category ? 
            this.articles.filter(a => a.category === category) : 
            this.articles;
        this.renderArticles(filtered);
    }

    // Blog Posts
    async loadBlogPosts() {
        const container = document.getElementById('blog-container');
        const loading = document.getElementById('blog-loading');
        
        if (!container) return;

        loading.style.display = 'flex';
        container.innerHTML = '';

        try {
            const blogPosts = await this.apiCall('/blog?limit=50');
            this.blogPosts = blogPosts;
            this.renderBlogPosts(blogPosts);
        } catch (error) {
            container.innerHTML = '<div class="error">Failed to load blog posts</div>';
        } finally {
            loading.style.display = 'none';
        }
    }

    renderBlogPosts(blogPosts) {
        const container = document.getElementById('blog-container');
        if (!container) return;

        container.innerHTML = blogPosts.map(post => `
            <div class="article-card" data-id="${post.id}">
                <div class="article-header">
                    <h3 class="article-title">${this.escapeHtml(post.blog_title)}</h3>
                    <div class="article-meta">
                        <span><i class="fas fa-calendar"></i> ${this.formatDate(post.publish_date)}</span>
                        <span><i class="fas fa-eye"></i> ${post.views} views</span>
                    </div>
                </div>
                <div class="article-content">
                    <p><strong>SEO Keywords:</strong> ${this.escapeHtml(post.seo_keywords)}</p>
                    <p>${this.escapeHtml(post.meta_description)}</p>
                </div>
                <div class="article-footer">
                    <div class="article-tags">
                        <span class="tag">Engagement: ${post.engagement_score.toFixed(2)}</span>
                    </div>
                    <div class="article-actions">
                        <a href="${post.published_url}" target="_blank" class="btn-small btn-primary">
                            <i class="fas fa-external-link-alt"></i> View Post
                        </a>
                    </div>
                </div>
            </div>
        `).join('');
    }

    // Analysis
    async loadAnalysis() {
        const container = document.getElementById('analysis-container');
        if (!container) return;

        try {
            const articles = await this.apiCall('/articles?limit=20');
            const analyzedArticles = [];

            for (const article of articles) {
                try {
                    const analysis = await this.apiCall(`/articles/${article.id}/analysis`);
                    analyzedArticles.push({ ...article, analysis });
                } catch (error) {
                    // Article not analyzed yet
                    analyzedArticles.push({ ...article, analysis: null });
                }
            }

            this.renderAnalysis(analyzedArticles);
        } catch (error) {
            container.innerHTML = '<div class="error">Failed to load analysis data</div>';
        }
    }

    renderAnalysis(articles) {
        const container = document.getElementById('analysis-container');
        if (!container) return;

        container.innerHTML = articles.map(article => `
            <div class="article-card" data-id="${article.id}">
                <div class="article-header">
                    <h3 class="article-title">${this.escapeHtml(article.title)}</h3>
                    <div class="article-meta">
                        <span><i class="fas fa-calendar"></i> ${this.formatDate(article.published_date)}</span>
                        <span class="${article.analysis ? 'text-success' : 'text-warning'}">
                            <i class="fas fa-${article.analysis ? 'check-circle' : 'clock'}"></i>
                            ${article.analysis ? 'Analyzed' : 'Pending'}
                        </span>
                    </div>
                </div>
                ${article.analysis ? `
                    <div class="article-content">
                        <div class="analysis-grid">
                            <div class="analysis-item">
                                <div class="analysis-label">Sentiment</div>
                                <div class="analysis-value ${this.getSentimentClass(article.analysis.sentiment_score)}">
                                    ${this.formatSentiment(article.analysis.sentiment_score)}
                                </div>
                            </div>
                            <div class="analysis-item">
                                <div class="analysis-label">Credibility</div>
                                <div class="analysis-value">${(article.analysis.credibility_score * 100).toFixed(1)}%</div>
                            </div>
                            <div class="analysis-item">
                                <div class="analysis-label">Bias Score</div>
                                <div class="analysis-value">${(article.analysis.bias_score * 100).toFixed(1)}%</div>
                            </div>
                        </div>
                    </div>
                ` : `
                    <div class="article-content">
                        <p class="text-secondary">This article has not been analyzed yet.</p>
                    </div>
                `}
                <div class="article-footer">
                    <div class="article-actions">
                        <button class="btn-small btn-info" onclick="newsAI.viewArticleAnalysis(${article.id})">
                            <i class="fas fa-chart-line"></i> Details
                        </button>
                        ${!article.analysis ? `
                            <button class="btn-small btn-success" onclick="newsAI.analyzeArticle(${article.id})">
                                <i class="fas fa-brain"></i> Analyze
                            </button>
                        ` : ''}
                    </div>
                </div>
            </div>
        `).join('');
    }

    // Control Panel Actions
    async manualScrape() {
        const button = document.getElementById('manual-scrape');
        button.disabled = true;
        button.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Scraping...';

        try {
            await this.apiCall('/scrape', {
                method: 'POST',
                body: JSON.stringify({
                    max_articles_per_source: 20
                })
            });
            this.showNotification('Scraping started successfully', 'success');
            
            // Refresh articles after a delay
            setTimeout(() => this.loadArticles(), 5000);
        } catch (error) {
            this.showNotification('Failed to start scraping', 'error');
        } finally {
            button.disabled = false;
            button.innerHTML = '<i class="fas fa-search"></i> Scrape News';
        }
    }

    async manualAnalyze() {
        const button = document.getElementById('manual-analyze');
        button.disabled = true;
        button.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Analyzing...';

        try {
            await this.apiCall('/analyze', {
                method: 'POST',
                body: JSON.stringify({
                    limit: 10
                })
            });
            this.showNotification('Analysis started successfully', 'success');
        } catch (error) {
            this.showNotification('Failed to start analysis', 'error');
        } finally {
            button.disabled = false;
            button.innerHTML = '<i class="fas fa-brain"></i> Analyze Articles';
        }
    }

    async runAnalysis() {
        const limit = document.getElementById('analysis-limit')?.value || 10;
        const loading = document.getElementById('analysis-loading');
        
        loading.style.display = 'flex';

        try {
            await this.apiCall('/analyze', {
                method: 'POST',
                body: JSON.stringify({
                    limit: parseInt(limit)
                })
            });
            this.showNotification('Analysis started successfully', 'success');
            
            // Refresh analysis after a delay
            setTimeout(() => this.loadAnalysis(), 10000);
        } catch (error) {
            this.showNotification('Failed to start analysis', 'error');
        } finally {
            loading.style.display = 'none';
        }
    }

    async healthCheck() {
        try {
            const health = await this.apiCall('/health');
            const statusIndicator = document.getElementById('status-indicator');
            const statusText = document.getElementById('status-text');
            
            if (health.status === 'healthy') {
                statusIndicator.style.color = 'var(--success-color)';
                statusText.textContent = 'System Healthy';
                this.showNotification('System is running normally', 'success');
            } else {
                statusIndicator.style.color = 'var(--danger-color)';
                statusText.textContent = 'System Issues';
                this.showNotification('System health check failed', 'error');
            }
        } catch (error) {
            const statusIndicator = document.getElementById('status-indicator');
            const statusText = document.getElementById('status-text');
            statusIndicator.style.color = 'var(--danger-color)';
            statusText.textContent = 'System Offline';
            this.showNotification('Cannot connect to system', 'error');
        }
    }

    // Article Actions
    async viewArticle(articleId) {
        try {
            const article = await this.apiCall(`/articles/${articleId}`);
            window.open(article.url, '_blank');
        } catch (error) {
            this.showNotification('Failed to load article', 'error');
        }
    }

    async analyzeArticle(articleId) {
        try {
            await this.apiCall('/analyze', {
                method: 'POST',
                body: JSON.stringify({
                    article_ids: [articleId],
                    limit: 1
                })
            });
            this.showNotification('Analysis started for article', 'success');
        } catch (error) {
            this.showNotification('Failed to start analysis', 'error');
        }
    }

    async viewArticleAnalysis(articleId) {
        try {
            const analysis = await this.apiCall(`/articles/${articleId}/analysis`);
            const article = await this.apiCall(`/articles/${articleId}`);
            this.showAnalysisModal(article, analysis);
        } catch (error) {
            this.showNotification('Analysis not available for this article', 'error');
        }
    }

    showAnalysisModal(article, analysis) {
        const modal = document.getElementById('analysisModal');
        const content = document.getElementById('modal-content');
        
        content.innerHTML = `
            <h3>${this.escapeHtml(article.title)}</h3>
            <div class="article-meta" style="margin-bottom: 2rem;">
                <span><i class="fas fa-calendar"></i> ${this.formatDate(article.published_date)}</span>
                <span><i class="fas fa-map-marker-alt"></i> ${article.location}</span>
                <span><i class="fas fa-tag"></i> ${article.category}</span>
            </div>
            
            <div class="analysis-grid">
                <div class="analysis-item">
                    <div class="analysis-label">Sentiment Score</div>
                    <div class="analysis-value ${this.getSentimentClass(analysis.sentiment_score)}">
                        ${this.formatSentiment(analysis.sentiment_score)}
                    </div>
                </div>
                <div class="analysis-item">
                    <div class="analysis-label">Credibility</div>
                    <div class="analysis-value">${(analysis.credibility_score * 100).toFixed(1)}%</div>
                </div>
                <div class="analysis-item">
                    <div class="analysis-label">Bias Score</div>
                    <div class="analysis-value">${(analysis.bias_score * 100).toFixed(1)}%</div>
                </div>
                <div class="analysis-item">
                    <div class="analysis-label">Fact Check</div>
                    <div class="analysis-value">${analysis.fact_check_status}</div>
                </div>
            </div>
            
            <div style="margin-top: 2rem;">
                <h4>Summary</h4>
                <p>${this.escapeHtml(analysis.summary)}</p>
            </div>
            
            <div style="margin-top: 2rem;">
                <h4>Keywords</h4>
                <div class="article-tags">
                    ${analysis.keywords.map(keyword => `<span class="tag">${keyword}</span>`).join('')}
                </div>
            </div>
            
            <div style="margin-top: 2rem;">
                <h4>Topics</h4>
                <div class="article-tags">
                    ${analysis.topics.map(topic => `<span class="tag">${topic}</span>`).join('')}
                </div>
            </div>
        `;
        
        modal.style.display = 'block';
    }

    closeModal() {
        document.getElementById('analysisModal').style.display = 'none';
    }

    // Utility Functions
    formatDate(dateString) {
        const date = new Date(dateString);
        return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'});
    }

    formatSentiment(score) {
        if (score > 0.3) return 'Positive';
        if (score < -0.3) return 'Negative';
        return 'Neutral';
    }

    getSentimentClass(score) {
        if (score > 0.3) return 'sentiment-positive';
        if (score < -0.3) return 'sentiment-negative';
        return 'sentiment-neutral';
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    showNotification(message, type = 'info') {
        const notification = document.getElementById('notification');
        notification.textContent = message;
        notification.className = `notification ${type}`;
        notification.classList.add('show');
        
        setTimeout(() => {
            notification.classList.remove('show');
        }, 3000);
    }

    // Periodic Updates
    startPeriodicUpdates() {
        // Update statistics every 5 minutes
        setInterval(() => {
            if (this.currentSection === 'dashboard' || this.currentSection === 'statistics') {
                this.loadStatistics();
            }
        }, 300000);

        // Update health status every 2 minutes
        setInterval(() => {
            this.healthCheck();
        }, 120000);
    }
}

// Initialize the application when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.newsAI = new NewsAIAgent();
});

// Export for module usage if needed
if (typeof module !== 'undefined' && module.exports) {
    module.exports = NewsAIAgent;
}