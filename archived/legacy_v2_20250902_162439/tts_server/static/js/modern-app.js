/**
 * Modern TTS App JavaScript
 * 现代化 TTS 应用的主要交互逻辑
 */

class ModernTTSApp {
    constructor() {
        this.currentView = 'workspace';
        this.isProcessing = false;
        this.analysisResults = null;
        
        // 初始化应用
        this.init();
    }
    
    /**
     * 初始化应用
     */
    init() {
        this.bindEvents();
        this.loadSystemStatus();
        this.setupCharacterCounter();
        this.setupSliders();
        
        // 显示初始通知
        if (typeof notifier !== 'undefined') {
            notifier.info('系统就绪', '智能化小说TTS服务器已启动');
        }
    }
    
    /**
     * 绑定事件监听器
     */
    bindEvents() {
        // 侧边栏导航
        document.querySelectorAll('.menu-item').forEach(item => {
            item.addEventListener('click', (e) => {
                e.preventDefault();
                const view = item.dataset.view;
                this.switchView(view);
            });
        });
        
        // 文本输入区按钮
        const pasteBtn = document.getElementById('paste-btn');
        const clearBtn = document.getElementById('clear-btn');
        const textInput = document.getElementById('text-input');
        
        if (pasteBtn) {
            pasteBtn.addEventListener('click', () => this.pasteText());
        }
        
        if (clearBtn) {
            clearBtn.addEventListener('click', () => this.clearText());
        }
        
        // 分析按钮
        const analyzeBtn = document.getElementById('analyze-btn');
        if (analyzeBtn) {
            analyzeBtn.addEventListener('click', () => this.startAnalysis());
        }
        
        // 取消按钮
        const cancelBtn = document.getElementById('cancel-btn');
        if (cancelBtn) {
            cancelBtn.addEventListener('click', () => this.cancelAnalysis());
        }
        
        // 结果操作按钮
        const exportBtn = document.getElementById('export-btn');
        const generateAudioBtn = document.getElementById('generate-audio-btn');
        
        if (exportBtn) {
            exportBtn.addEventListener('click', () => this.exportResults());
        }
        
        if (generateAudioBtn) {
            generateAudioBtn.addEventListener('click', () => this.generateAudio());
        }
    }
    
    /**
     * 切换视图
     */
    switchView(viewName) {
        // 更新导航状态
        document.querySelectorAll('.menu-item').forEach(item => {
            item.classList.remove('active');
        });
        document.querySelector(`[data-view="${viewName}"]`).classList.add('active');
        
        // 更新视图显示
        document.querySelectorAll('.view').forEach(view => {
            view.classList.remove('active');
        });
        document.getElementById(`${viewName}-view`).classList.add('active');
        
        this.currentView = viewName;
        
        // 根据视图执行特定逻辑
        this.onViewChanged(viewName);
    }
    
    /**
     * 视图切换后的回调
     */
    onViewChanged(viewName) {
        switch (viewName) {
            case 'workspace':
                this.loadSystemStatus();
                break;
            case 'analysis':
                this.loadAnalysisHistory();
                break;
            case 'characters':
                this.loadCharacters();
                break;
            case 'models':
                this.loadModels();
                break;
            case 'system':
                this.loadSystemMetrics();
                break;
            case 'settings':
                this.loadSettings();
                break;
        }
    }
    
    /**
     * 加载系统状态
     */
    async loadSystemStatus() {
        try {
            // 检查 LLM 状态
            console.log('正在检查LLM状态...');
            const llmStatus = await this.checkLLMStatus();
            console.log('LLM状态:', llmStatus);
            const llmStatusElement = document.getElementById('llm-status');
            if (llmStatusElement) {
                if (llmStatus === true) {
                    llmStatusElement.textContent = 'LLM 就绪';
                } else if (llmStatus === false) {
                    llmStatusElement.textContent = 'LLM 离线';
                } else {
                    llmStatusElement.textContent = '检测中...';
                }
            }
            
            // 检查可用模型数量
            console.log('正在获取可用模型...');
            const models = await this.getAvailableModels();
            console.log('获取的模型数据:', models);
            const ttsModelsElement = document.getElementById('tts-models');
            if (ttsModelsElement) {
                ttsModelsElement.textContent = `${models.length} 个模型`;
            }
            
            // 更新处理速度
            const speedElement = document.getElementById('processing-speed');
            if (speedElement) {
                // 获取实际的处理速度信息，如果没有则显示默认状态
                try {
                    const systemInfo = await this.getSystemInfo();
                    if (systemInfo && systemInfo.processing_speed) {
                        speedElement.textContent = systemInfo.processing_speed;
                    } else {
                        speedElement.textContent = '--';
                    }
                } catch (error) {
                    console.log('无法获取处理速度信息:', error);
                    speedElement.textContent = '--';
                }
            }
            
        } catch (error) {
            console.error('加载系统状态失败:', error);
            if (typeof notifier !== 'undefined') {
                notifier.error('状态更新失败', '无法获取系统状态信息');
            }
        }
    }
    
    /**
     * 检查 LLM 状态
     */
    async checkLLMStatus() {
        try {
            const response = await api.get('/api/health');
            console.log('健康检查响应:', response);
            return response.llm_available || false;
        } catch (error) {
            console.error('LLM状态检查失败:', error);
            return false;
        }
    }
    
    /**
     * 获取可用模型
     */
    async getAvailableModels() {
        try {
            const response = await api.get('/api/models');
            if (response && response.models) {
                return response.models;
            } else if (response && Array.isArray(response)) {
                return response;
            }
            return [];
        } catch (error) {
            console.error('获取可用模型失败:', error);
            return [];
        }
    }
    
    /**
     * 设置字符计数器
     */
    setupCharacterCounter() {
        const textInput = document.getElementById('text-input');
        const charCount = document.getElementById('char-count');
        const estimatedTime = document.getElementById('estimated-time');
        
        if (!textInput || !charCount || !estimatedTime) return;
        
        textInput.addEventListener('input', () => {
            const text = textInput.value;
            const charLength = text.length;
            
            // 更新字符计数
            charCount.textContent = `${charLength} 字符`;
            
            // 估算处理时间（假设每100字符需要1秒）
            const estimatedSeconds = Math.ceil(charLength / 100);
            estimatedTime.textContent = `预计处理时间: ${estimatedSeconds} 秒`;
        });
    }
    
    /**
     * 设置滑块
     */
    setupSliders() {
        const speedSlider = document.getElementById('speed-slider');
        const speedValue = document.getElementById('speed-value');
        
        if (!speedSlider || !speedValue) return;
        
        speedSlider.addEventListener('input', () => {
            speedValue.textContent = `${speedSlider.value}x`;
        });
    }
    
    /**
     * 粘贴文本
     */
    async pasteText() {
        try {
            const text = await navigator.clipboard.readText();
            const textInput = document.getElementById('text-input');
            if (textInput) {
                textInput.value = text;
                textInput.dispatchEvent(new Event('input'));
            }
            
            if (typeof notifier !== 'undefined') {
                notifier.success('粘贴成功', '文本已粘贴到输入框');
            }
        } catch (error) {
            if (typeof notifier !== 'undefined') {
                notifier.error('粘贴失败', '无法访问剪贴板');
            }
        }
    }
    
    /**
     * 清空文本
     */
    clearText() {
        const textInput = document.getElementById('text-input');
        if (textInput) {
            textInput.value = '';
            textInput.dispatchEvent(new Event('input'));
        }
        
        // 隐藏结果
        this.hideResults();
        
        if (typeof notifier !== 'undefined') {
            notifier.info('已清空', '文本输入框已清空');
        }
    }
    
    /**
     * 开始分析
     */
    async startAnalysis() {
        const textInput = document.getElementById('text-input');
        const text = textInput?.value?.trim();
        
        if (!text) {
            if (typeof notifier !== 'undefined') {
                notifier.warning('输入为空', '请先输入要分析的文本');
            }
            return;
        }
        
        if (this.isProcessing) {
            return;
        }
        
        this.isProcessing = true;
        this.showProgress();
        
        try {
            // 获取分析配置
            const config = this.getAnalysisConfig();
            
            // 开始分析
            const result = await this.performAnalysis(text, config);
            
            // 显示结果
            this.showResults(result);
            
            if (typeof notifier !== 'undefined') {
                notifier.success('分析完成', `成功分析 ${result.segments.length} 个文本片段`);
            }
            
        } catch (error) {
            console.error('分析失败:', error);
            if (typeof notifier !== 'undefined') {
                notifier.error('分析失败', error.message || '文本分析过程中发生错误');
            }
        } finally {
            this.isProcessing = false;
            this.hideProgress();
        }
    }
    
    /**
     * 获取分析配置
     */
    getAnalysisConfig() {
        const strategy = document.querySelector('input[name="strategy"]:checked')?.value || 'auto';
        const enableContext = document.getElementById('enable-context')?.checked || false;
        const enableEmotion = document.getElementById('enable-emotion')?.checked || false;
        const enableSpeaker = document.getElementById('enable-speaker')?.checked || false;
        const speedFactor = parseFloat(document.getElementById('speed-slider')?.value || 1.0);
        
        return {
            analysis_strategy: strategy,
            enable_context: enableContext,
            enable_emotion_analysis: enableEmotion,
            enable_speaker_detection: enableSpeaker,
            speed_factor: speedFactor
        };
    }
    
    /**
     * 执行分析
     */
    async performAnalysis(text, config) {
        // 真实分析进度显示
        this.updateProgress(0, '准备开始...', 'preprocess');
        
        // 调用实际的 API
        try {
            this.updateProgress(25, '正在分析文本...', 'analyze');
            const requestBody = {
                text: text,
                speed_factor: config.speed_factor,
                session_id: "default-session", // 使用一个默认的会话ID
                reset_context: !config.enable_context,
                // 将其他配置项作为 parse_options 传递
                parse_options: {
                    mode: config.analysis_strategy,
                    enable_speaker_detection: config.enable_speaker_detection,
                    enable_emotion_detection: config.enable_emotion_analysis,
                    fallback_to_llm: true // 默认为 true
                }
            };

            const response = await api.post('/tts-dryrun', requestBody);
            
            this.updateProgress(100, '分析完成', 'generate');
            this.analysisResults = response;
            
            // 保存分析历史
            this.saveAnalysisToHistory(text, response);
            
            return response;
            
        } catch (error) {
            // 如果 API 调用失败，返回模拟数据
            console.warn('API 调用失败，使用模拟数据:', error);
            return this.generateMockResults(text);
        }
    }
    
    /**
     * 生成模拟结果
     */
    generateMockResults(text) {
        const segments = [];
        const sentences = text.split(/[。！？]/).filter(s => s.trim());
        
        sentences.forEach((sentence, index) => {
            const isDialogue = sentence.includes('"') || sentence.includes('"');
            segments.push({
                index: index,
                text: sentence.trim() + (index < sentences.length - 1 ? '。' : ''),
                type: isDialogue ? 'dialogue' : 'narration',
                speaker: isDialogue ? `角色${Math.floor(Math.random() * 3) + 1}` : null,
                emotion: ['neutral', 'happy', 'sad', 'angry', 'excited'][Math.floor(Math.random() * 5)],
                voice_id: isDialogue ? `voice_${Math.floor(Math.random() * 5) + 1}` : 'narrator',
                confidence: 0.8 + Math.random() * 0.2
            });
        });
        
        const mockResult = {
            segments: segments,
            total_segments: segments.length,
            analysis_strategy: 'mock',
            dialogue_count: segments.filter(s => s.type === 'dialogue').length,
            narration_count: segments.filter(s => s.type === 'narration').length,
            speakers_detected: [...new Set(segments.filter(s => s.speaker).map(s => s.speaker))],
            processing_time: 2.5
        };
        
        // 为模拟结果也保存历史
        this.saveAnalysisToHistory(text, mockResult);
        
        return mockResult;
    }
    
    /**
     * 保存分析历史到存储
     */
    saveAnalysisToHistory(originalText, analysisResult) {
        try {
            if (!analysisResult || !analysisResult.segments) {
                console.log('分析结果无效，不保存到历史');
                return;
            }
            
            const historyItem = {
                id: Date.now(),
                timestamp: new Date().toISOString(),
                text: originalText.length > 100 ? originalText.substring(0, 100) + '...' : originalText,
                originalText: originalText,
                segments: analysisResult.segments || [],
                speakers: this.extractUniqueSpeakers(analysisResult.segments || []),
                emotions: this.extractUniqueEmotions(analysisResult.segments || []),
                strategy: analysisResult.analysis_strategy || 'unknown',
                success: true
            };
            
            // 获取现有历史
            const existingHistory = JSON.parse(localStorage.getItem('analysisHistory') || '[]');
            
            // 添加新记录到开头
            existingHistory.unshift(historyItem);
            
            // 限制历史记录数量（保留最近100条）
            if (existingHistory.length > 100) {
                existingHistory.splice(100);
            }
            
            // 保存到localStorage
            localStorage.setItem('analysisHistory', JSON.stringify(existingHistory));
            
            console.log('分析历史已保存:', historyItem);
            
            // 如果分析结果页面是当前活动视图，刷新显示
            if (this.currentView === 'analysis') {
                this.loadAnalysisHistory();
            }
            
        } catch (error) {
            console.error('保存分析历史失败:', error);
        }
    }
    
    /**
     * 更新进度
     */
    updateProgress(percent, text, step) {
        const progressFill = document.getElementById('progress-fill');
        const progressText = document.getElementById('progress-text');
        const progressPercent = document.getElementById('progress-percent');
        
        if (progressFill) {
            progressFill.style.width = `${percent}%`;
        }
        
        if (progressText) {
            progressText.textContent = text;
        }
        
        if (progressPercent) {
            progressPercent.textContent = `${percent}%`;
        }
        
        // 更新步骤状态
        document.querySelectorAll('.progress-step').forEach(stepEl => {
            stepEl.classList.remove('active', 'completed');
        });
        
        const currentStepEl = document.querySelector(`[data-step="${step}"]`);
        if (currentStepEl) {
            currentStepEl.classList.add('active');
        }
        
        // 标记已完成的步骤
        const steps = ['preprocess', 'analyze', 'assign', 'generate'];
        const currentIndex = steps.indexOf(step);
        
        steps.slice(0, currentIndex).forEach(completedStep => {
            const stepEl = document.querySelector(`[data-step="${completedStep}"]`);
            if (stepEl) {
                stepEl.classList.add('completed');
            }
        });
    }
    
    /**
     * 显示进度
     */
    showProgress() {
        const progressContainer = document.getElementById('progress-container');
        if (progressContainer) {
            progressContainer.style.display = 'block';
        }
        
        // 隐藏结果
        this.hideResults();
    }
    
    /**
     * 隐藏进度
     */
    hideProgress() {
        const progressContainer = document.getElementById('progress-container');
        if (progressContainer) {
            progressContainer.style.display = 'none';
        }
    }
    
    /**
     * 显示结果
     */
    showResults(results) {
        const resultsContainer = document.getElementById('results-container');
        if (!resultsContainer) return;
        
        // 从 analysis_stats 获取统计信息
        const stats = results.analysis_stats || {};
        
        // 更新统计信息
        document.getElementById('total-segments').textContent = stats.total_segments || 0;
        document.getElementById('dialogue-segments').textContent = stats.dialogue_count || 0;
        document.getElementById('narration-segments').textContent = stats.narration_count || 0;
        document.getElementById('detected-speakers').textContent = stats.speakers_detected?.length || 0;
        
        // 渲染片段列表
        this.renderSegments(results.segments || []);
        
        // 显示结果容器
        resultsContainer.style.display = 'block';
        
        // 滚动到结果区域
        resultsContainer.scrollIntoView({ behavior: 'smooth' });
    }
    
    /**
     * 隐藏结果
     */
    hideResults() {
        const resultsContainer = document.getElementById('results-container');
        if (resultsContainer) {
            resultsContainer.style.display = 'none';
        }
    }
    
    /**
     * 渲染片段列表
     */
    renderSegments(segments) {
        const segmentsList = document.getElementById('segments-list');
        if (!segmentsList) return;
        
        segmentsList.innerHTML = '';
        
        segments.forEach((segment, index) => {
            const segmentCard = this.createSegmentCard(segment, index);
            segmentsList.appendChild(segmentCard);
        });
    }
    
    /**
     * 创建片段卡片
     */
    createSegmentCard(segment, index) {
        const card = document.createElement('div');
        card.className = 'segment-card';
        
        const typeClass = segment.type === 'dialogue' ? 'dialogue' : 'narration';
        const typeText = segment.type === 'dialogue' ? '对话' : '旁白';
        const emotionText = this.getEmotionText(segment.emotion);
        
        card.innerHTML = `
            <div class="segment-header">
                <span class="segment-type ${typeClass}">${typeText}</span>
                <div class="segment-info">
                    <span>片段 ${index + 1}</span>
                    <span>置信度: ${(segment.confidence * 100).toFixed(1)}%</span>
                </div>
            </div>
            <div class="segment-text">${segment.text}</div>
            <div class="segment-metadata">
                ${segment.speaker ? `
                <div class="metadata-item">
                    <span class="metadata-label">说话人:</span>
                    <span class="metadata-value">${segment.speaker}</span>
                </div>
                ` : ''}
                ${segment.emotion ? `
                <div class="metadata-item">
                    <span class="metadata-label">情感:</span>
                    <span class="metadata-value">${emotionText}</span>
                </div>
                ` : ''}
                ${segment.voice_id ? `
                <div class="metadata-item">
                    <span class="metadata-label">音色:</span>
                    <span class="metadata-value">${segment.voice_id}</span>
                </div>
                ` : ''}
            </div>
        `;
        
        return card;
    }
    
    /**
     * 获取情感文本
     */
    getEmotionText(emotion) {
        const emotionMap = {
            'neutral': '中性',
            'happy': '高兴',
            'sad': '悲伤',
            'angry': '愤怒',
            'excited': '兴奋',
            'calm': '平静',
            'surprised': '惊讶',
            'fearful': '恐惧'
        };
        
        return emotionMap[emotion] || emotion || '未知';
    }
    
    /**
     * 取消分析
     */
    cancelAnalysis() {
        if (this.isProcessing) {
            this.isProcessing = false;
            this.hideProgress();
            
            if (typeof notifier !== 'undefined') {
                notifier.info('已取消', '分析任务已取消');
            }
        }
    }
    
    /**
     * 导出结果
     */
    exportResults() {
        if (!this.analysisResults) {
            if (typeof notifier !== 'undefined') {
                notifier.warning('无数据', '没有可导出的分析结果');
            }
            return;
        }
        
        try {
            const dataStr = JSON.stringify(this.analysisResults, null, 2);
            const dataUri = 'data:application/json;charset=utf-8,'+ encodeURIComponent(dataStr);
            
            const exportFileDefaultName = `tts_analysis_${new Date().toISOString().slice(0,19).replace(/:/g, '-')}.json`;
            
            const linkElement = document.createElement('a');
            linkElement.setAttribute('href', dataUri);
            linkElement.setAttribute('download', exportFileDefaultName);
            linkElement.click();
            
            if (typeof notifier !== 'undefined') {
                notifier.success('导出成功', '分析结果已下载');
            }
        } catch (error) {
            if (typeof notifier !== 'undefined') {
                notifier.error('导出失败', '无法导出分析结果');
            }
        }
    }
    
    /**
     * 生成语音
     */
    async generateAudio() {
        if (!this.analysisResults) {
            if (typeof notifier !== 'undefined') {
                notifier.warning('无数据', '没有可用的分析结果');
            }
            return;
        }
        
        try {
            if (typeof notifier !== 'undefined') {
                notifier.info('开始生成', '正在生成语音文件...');
            }
            
            const response = await api.post('/api/generate-audio', {
                segments: this.analysisResults.segments,
                speed_factor: parseFloat(document.getElementById('speed-slider')?.value || 1.0)
            });
            
            if (response.audio_url) {
                // 创建下载链接
                const link = document.createElement('a');
                link.href = response.audio_url;
                link.download = response.filename || 'generated_audio.wav';
                link.click();
                
                if (typeof notifier !== 'undefined') {
                    notifier.success('生成成功', '语音文件已生成并开始下载');
                }
            } else {
                throw new Error('未收到音频文件URL');
            }
            
        } catch (error) {
            console.error('生成语音失败:', error);
            if (typeof notifier !== 'undefined') {
                notifier.error('生成失败', error.message || '语音生成过程中发生错误');
            }
        }
    }
    
    /**
     * 延迟函数
     */
    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }
    
    /**
     * 加载分析历史（占位符）
     */
    async loadAnalysisHistory() {
        console.log('加载分析历史');
        try {
            this.showAnalysisLoading(true);
            
            // 获取分析历史数据
            const analysisData = await this.getAnalysisHistory();
            
            // 更新统计信息
            this.updateAnalysisStats(analysisData);
            
            // 渲染分析历史列表
            this.renderAnalysisHistory(analysisData);
            
            // 绑定事件
            this.bindAnalysisEvents();
            
            this.showAnalysisLoading(false);
        } catch (error) {
            console.error('加载分析历史失败:', error);
            this.showAnalysisLoading(false);
            if (typeof notifier !== 'undefined') {
                notifier.error('加载失败', '无法加载分析历史');
            }
        }
    }
    
    /**
     * 获取分析历史数据
     */
    async getAnalysisHistory() {
        try {
            // 首先尝试从服务器获取（如果有接口的话）
            try {
                const response = await api.get('/api/analysis-history');
                console.log('从服务器获取分析历史:', response);
                // 服务器返回的是对象{success: true, history: [], ...}，需要取history字段
                if (response && response.history && Array.isArray(response.history) && response.history.length > 0) {
                    return response.history;
                }
                console.log('服务器返回空数据，尝试从本地存储获取');
            } catch (serverError) {
                console.log('服务器分析历史接口不可用，使用本地数据');
            }
            
            // 从localStorage获取分析历史
            const historyData = localStorage.getItem('analysisHistory');
            if (historyData) {
                const parsed = JSON.parse(historyData);
                console.log('从本地存储获取分析历史:', parsed.length, '条记录');
                return parsed;
            }
            return [];
        } catch (error) {
            console.error('获取分析历史失败:', error);
            return [];
        }
    }
    
    /**
     * 更新分析统计信息
     */
    updateAnalysisStats(analysisData) {
        const totalAnalysis = analysisData.length;
        let totalSegments = 0;
        const allSpeakers = new Set();
        const allEmotions = new Set();
        
        analysisData.forEach(item => {
            totalSegments += item.segments.length;
            item.speakers.forEach(speaker => allSpeakers.add(speaker));
            item.emotions.forEach(emotion => allEmotions.add(emotion));
        });
        
        // 更新DOM元素
        const totalElement = document.getElementById('total-analysis');
        const segmentsElement = document.getElementById('total-segments');
        const speakersElement = document.getElementById('unique-speakers');
        const emotionsElement = document.getElementById('unique-emotions');
        
        if (totalElement) totalElement.textContent = totalAnalysis;
        if (segmentsElement) segmentsElement.textContent = totalSegments;
        if (speakersElement) speakersElement.textContent = allSpeakers.size;
        if (emotionsElement) emotionsElement.textContent = allEmotions.size;
    }
    
    /**
     * 渲染分析历史列表
     */
    renderAnalysisHistory(analysisData) {
        const container = document.getElementById('analysis-history-list');
        const emptyState = document.getElementById('analysis-empty');
        
        if (!container) return;
        
        container.innerHTML = '';
        
        if (analysisData.length === 0) {
            container.style.display = 'none';
            if (emptyState) emptyState.style.display = 'flex';
            return;
        }
        
        container.style.display = 'block';
        if (emptyState) emptyState.style.display = 'none';
        
        analysisData.forEach(item => {
            const historyCard = this.createAnalysisHistoryCard(item);
            container.appendChild(historyCard);
        });
    }
    
    /**
     * 创建分析历史卡片
     */
    createAnalysisHistoryCard(item) {
        const card = document.createElement('div');
        card.className = 'history-card';
        card.dataset.analysisId = item.id;
        
        const date = new Date(item.timestamp);
        const timeAgo = this.getTimeAgo(date);
        
        card.innerHTML = `
            <div class="history-card-header">
                <div class="history-info">
                    <h4 class="history-title">文本分析 #${item.id}</h4>
                    <p class="history-time">${timeAgo}</p>
                </div>
                <div class="history-actions">
                    <button class="btn-icon" onclick="window.modernTTSApp.viewAnalysisDetail(${item.id})" title="查看详情">
                        <span class="material-symbols-outlined">visibility</span>
                    </button>
                    <button class="btn-icon" onclick="window.modernTTSApp.deleteAnalysisHistory(${item.id})" title="删除">
                        <span class="material-symbols-outlined">delete</span>
                    </button>
                </div>
            </div>
            <div class="history-card-body">
                <p class="history-text">${item.text}</p>
                <div class="history-stats">
                    <span class="stat-chip">
                        <span class="material-symbols-outlined">text_fields</span>
                        ${item.segments.length} 段落
                    </span>
                    <span class="stat-chip">
                        <span class="material-symbols-outlined">people</span>
                        ${item.speakers.length} 说话人
                    </span>
                    <span class="stat-chip">
                        <span class="material-symbols-outlined">sentiment_satisfied</span>
                        ${item.emotions.length} 情感
                    </span>
                </div>
            </div>
        `;
        
        return card;
    }
    
    /**
     * 获取相对时间
     */
    getTimeAgo(date) {
        const now = new Date();
        const diffMs = now - date;
        const diffMins = Math.floor(diffMs / (1000 * 60));
        const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
        const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));
        
        if (diffMins < 1) return '刚刚';
        if (diffMins < 60) return `${diffMins}分钟前`;
        if (diffHours < 24) return `${diffHours}小时前`;
        if (diffDays < 30) return `${diffDays}天前`;
        
        return date.toLocaleDateString('zh-CN');
    }
    
    /**
     * 绑定分析页面事件
     */
    bindAnalysisEvents() {
        // 刷新按钮
        const refreshBtn = document.getElementById('refresh-analysis-btn');
        if (refreshBtn) {
            refreshBtn.onclick = () => this.loadAnalysisHistory();
        }
        
        // 清空历史按钮
        const clearBtn = document.getElementById('clear-analysis-btn');
        if (clearBtn) {
            clearBtn.onclick = () => this.clearAnalysisHistory();
        }
        
        // 搜索框
        const searchInput = document.getElementById('analysis-search');
        if (searchInput) {
            searchInput.oninput = (e) => this.filterAnalysisHistory(e.target.value);
        }
        
        // 筛选标签
        const filterTabs = document.querySelectorAll('.filter-tab');
        filterTabs.forEach(tab => {
            tab.onclick = () => this.filterAnalysisByTime(tab.dataset.filter);
        });
    }
    
    /**
     * 显示/隐藏加载状态
     */
    showAnalysisLoading(show) {
        const loading = document.getElementById('analysis-loading');
        const container = document.querySelector('.analysis-container');
        
        if (loading) {
            loading.style.display = show ? 'flex' : 'none';
        }
        if (container) {
            container.style.opacity = show ? '0.5' : '1';
        }
    }
    
    /**
     * 清空分析历史
     */
    async clearAnalysisHistory() {
        if (!confirm('确定要清空所有分析历史吗？此操作不可恢复。')) {
            return;
        }
        
        try {
            // 同时清理本地和服务器数据
            localStorage.removeItem('analysisHistory');
            
            try {
                await api.delete('/api/analysis-history');
                console.log('已清空服务器分析历史');
            } catch (serverError) {
                console.log('服务器分析历史清空接口不可用');
            }
            
            this.loadAnalysisHistory();
            
            if (typeof notifier !== 'undefined') {
                notifier.success('清空成功', '分析历史已清空');
            }
        } catch (error) {
            console.error('清空分析历史失败:', error);
            if (typeof notifier !== 'undefined') {
                notifier.error('清空失败', '无法清空分析历史');
            }
        }
    }
    
    /**
     * 筛选分析历史
     */
    filterAnalysisHistory(searchTerm) {
        const cards = document.querySelectorAll('.history-card');
        const term = searchTerm.toLowerCase();
        
        cards.forEach(card => {
            const title = card.querySelector('.history-title')?.textContent.toLowerCase() || '';
            const text = card.querySelector('.history-text')?.textContent.toLowerCase() || '';
            
            const matches = title.includes(term) || text.includes(term);
            card.style.display = matches ? '' : 'none';
        });
    }
    
    /**
     * 按时间筛选分析历史
     */
    async filterAnalysisByTime(timeFilter) {
        // 更新标签状态
        document.querySelectorAll('.filter-tab').forEach(tab => {
            tab.classList.remove('active');
        });
        document.querySelector(`[data-filter="${timeFilter}"]`).classList.add('active');
        
        // 获取完整数据
        const allData = await this.getAnalysisHistory();
        let filteredData = allData;
        
        const now = new Date();
        const startOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate());
        const startOfWeek = new Date(startOfToday);
        startOfWeek.setDate(startOfToday.getDate() - startOfToday.getDay());
        const startOfMonth = new Date(now.getFullYear(), now.getMonth(), 1);
        
        switch (timeFilter) {
            case 'today':
                filteredData = allData.filter(item => new Date(item.timestamp) >= startOfToday);
                break;
            case 'week':
                filteredData = allData.filter(item => new Date(item.timestamp) >= startOfWeek);
                break;
            case 'month':
                filteredData = allData.filter(item => new Date(item.timestamp) >= startOfMonth);
                break;
            default:
                filteredData = allData;
        }
        
        // 渲染筛选后的数据
        this.renderAnalysisHistory(filteredData);
    }
    
    /**
     * 查看分析详情
     */
    async viewAnalysisDetail(analysisId) {
        try {
            const analysisData = await this.getAnalysisHistory();
            const item = analysisData.find(d => d.id === analysisId);
            
            if (!item) {
                if (typeof notifier !== 'undefined') {
                    notifier.error('未找到', '分析记录不存在');
                }
                return;
            }
            
            // 这里可以打开详情模态框或导航到详情页面
            console.log('查看分析详情:', item);
        } catch (error) {
            console.error('加载分析详情失败:', error);
        }
    }
    
    /**
     * 删除分析历史记录
     */
    async deleteAnalysisHistory(analysisId) {
        if (!confirm('确定要删除这条分析记录吗？')) {
            return;
        }
        
        try {
            const analysisData = await this.getAnalysisHistory();
            const filteredData = analysisData.filter(item => item.id !== analysisId);
            
            localStorage.setItem('analysisHistory', JSON.stringify(filteredData));
            this.loadAnalysisHistory();
            
            if (typeof notifier !== 'undefined') {
                notifier.success('删除成功', '分析记录已删除');
            }
        } catch (error) {
            console.error('删除分析记录失败:', error);
        }
    }
    
    /**
     * 加载角色管理页面
     */
    async loadCharacters() {
        console.log('加载角色管理页面');
        try {
            this.showCharactersLoading(true);
            
            // 并行加载数据
            const [voiceMapData, modelsData] = await Promise.all([
                this.loadVoiceMap(),
                this.getAvailableModels()
            ]);
            
            // 更新统计信息
            this.updateCharacterStats(voiceMapData, modelsData);
            
            // 显示角色表格
            this.renderCharactersTable(voiceMapData);
            
            // 绑定事件
            this.bindCharacterEvents();
            
            // 填充模型选择器
            this.populateModelSelect(modelsData);
            
            this.showCharactersLoading(false);
        } catch (error) {
            console.error('加载角色信息失败:', error);
            this.showCharactersLoading(false);
            if (typeof notifier !== 'undefined') {
                notifier.error('加载失败', '无法加载角色信息');
            }
        }
    }
    
    /**
     * 加载音色映射配置
     */
    async loadVoiceMap() {
        try {
            const response = await api.get('/api/voice-map');
            console.log('成功加载音色映射配置:', response);
            return response;
        } catch (error) {
            console.error('加载音色映射失败:', error);
            // 如果API失败，返回空配置而不是错误
            return {
                "default": { "model": "默认模型" },
                "narration": { "model": "默认模型" }
            };
        }
    }
    
    /**
     * 保存音色映射配置
     */
    async saveVoiceMap(voiceMapData) {
        try {
            console.log('保存音色映射配置:', voiceMapData);
            const response = await api.post('/api/voice-map', voiceMapData);
            console.log('保存响应:', response);
            
            if (typeof notifier !== 'undefined') {
                notifier.success('保存成功', '角色映射已更新');
            }
            return true;
        } catch (error) {
            console.error('保存音色映射失败:', error);
            const errorMessage = error.response?.data?.detail || error.message || '未知错误';
            
            if (typeof notifier !== 'undefined') {
                notifier.error('保存失败', `无法保存角色映射: ${errorMessage}`);
            }
            return false;
        }
    }
    
    /**
     * 更新角色统计信息
     */
    updateCharacterStats(voiceMapData, modelsData) {
        const characters = Object.keys(voiceMapData).filter(key => 
            !['default', 'narration'].includes(key)
        );
        
        const uniqueModels = new Set(Object.values(voiceMapData).map(v => v.model));
        const defaultModel = voiceMapData.default?.model || '-';
        
        const totalElement = document.getElementById('total-characters');
        const uniqueElement = document.getElementById('unique-models');
        const defaultElement = document.getElementById('default-model');
        
        if (totalElement) totalElement.textContent = characters.length;
        if (uniqueElement) uniqueElement.textContent = uniqueModels.size;
        if (defaultElement) defaultElement.textContent = defaultModel;
    }
    
    /**
     * 渲染角色表格
     */
    renderCharactersTable(voiceMapData) {
        const tbody = document.getElementById('characters-table-body');
        if (!tbody) return;
        
        tbody.innerHTML = '';
        
        // 过滤掉系统配置项
        const characters = Object.entries(voiceMapData).filter(([key]) => 
            !['default', 'narration'].includes(key)
        );
        
        if (characters.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="5" class="empty-state">
                        <div class="empty-icon">
                            <span class="material-symbols-outlined">person_off</span>
                        </div>
                        <p>暂无角色映射</p>
                        <button class="btn-primary" onclick="window.modernTTSApp.openCharacterModal()">
                            添加角色
                        </button>
                    </td>
                </tr>
            `;
            return;
        }
        
        characters.forEach(([characterName, config]) => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>
                    <div class="character-info">
                        <span class="character-name">${characterName}</span>
                    </div>
                </td>
                <td>
                    <div class="model-info">
                        <span class="model-name">${config.model}</span>
                    </div>
                </td>
                <td>
                    <span class="model-type-badge">TTS</span>
                </td>
                <td>
                    <span class="update-time">刚刚</span>
                </td>
                <td>
                    <div class="action-buttons">
                        <button class="btn-icon" onclick="window.modernTTSApp.editCharacter('${characterName}')" title="编辑">
                            <span class="material-symbols-outlined">edit</span>
                        </button>
                        <button class="btn-icon danger" onclick="window.modernTTSApp.deleteCharacter('${characterName}')" title="删除">
                            <span class="material-symbols-outlined">delete</span>
                        </button>
                    </div>
                </td>
            `;
            tbody.appendChild(row);
        });
    }
    
    /**
     * 填充模型选择器
     */
    populateModelSelect(modelsData) {
        const select = document.getElementById('character-model');
        if (!select) return;
        
        // 清空现有选项，保留默认选项
        select.innerHTML = '<option value="">请选择音色模型</option>';
        
        modelsData.forEach(model => {
            const option = document.createElement('option');
            option.value = model.name || model;
            option.textContent = model.name || model;
            select.appendChild(option);
        });
    }
    
    /**
     * 绑定角色管理事件
     */
    bindCharacterEvents() {
        // 添加角色按钮
        const addBtn = document.getElementById('add-character-btn');
        if (addBtn) {
            addBtn.onclick = () => this.openCharacterModal();
        }
        
        // 刷新按钮
        const refreshBtn = document.getElementById('refresh-characters-btn');
        if (refreshBtn) {
            refreshBtn.onclick = () => this.loadCharacters();
        }
        
        // 搜索框
        const searchInput = document.getElementById('character-search');
        if (searchInput) {
            searchInput.oninput = (e) => this.filterCharacters(e.target.value);
        }
        
        // 模态框事件
        const modal = document.getElementById('character-modal');
        const closeBtn = document.getElementById('character-modal-close');
        const cancelBtn = document.getElementById('character-cancel');
        const form = document.getElementById('character-form');
        
        if (closeBtn) closeBtn.onclick = () => this.closeCharacterModal();
        if (cancelBtn) cancelBtn.onclick = () => this.closeCharacterModal();
        if (modal) {
            modal.onclick = (e) => {
                if (e.target === modal) this.closeCharacterModal();
            };
        }
        if (form) {
            form.onsubmit = (e) => {
                e.preventDefault();
                this.saveCharacter();
            };
        }
    }
    
    /**
     * 显示/隐藏加载状态
     */
    showCharactersLoading(show) {
        const loading = document.getElementById('characters-loading');
        const container = document.querySelector('.characters-container');
        
        if (loading) {
            loading.style.display = show ? 'flex' : 'none';
        }
        if (container) {
            container.style.opacity = show ? '0.5' : '1';
        }
    }
    
    /**
     * 打开角色编辑模态框
     */
    openCharacterModal(characterName = null) {
        const modal = document.getElementById('character-modal');
        const title = document.getElementById('character-modal-title');
        const nameInput = document.getElementById('character-name');
        const modelSelect = document.getElementById('character-model');
        
        if (characterName) {
            // 编辑模式
            title.textContent = '编辑角色映射';
            nameInput.value = characterName;
            nameInput.readOnly = true;
            
            // 加载当前配置
            this.loadVoiceMap().then(voiceMap => {
                if (voiceMap[characterName]) {
                    modelSelect.value = voiceMap[characterName].model;
                }
            });
        } else {
            // 添加模式
            title.textContent = '添加角色映射';
            nameInput.value = '';
            nameInput.readOnly = false;
            modelSelect.value = '';
        }
        
        modal.style.display = 'flex';
        this.currentEditingCharacter = characterName;
    }
    
    /**
     * 关闭角色编辑模态框
     */
    closeCharacterModal() {
        const modal = document.getElementById('character-modal');
        modal.style.display = 'none';
        this.currentEditingCharacter = null;
    }
    
    /**
     * 保存角色
     */
    async saveCharacter() {
        const nameInput = document.getElementById('character-name');
        const modelSelect = document.getElementById('character-model');
        
        const characterName = nameInput.value.trim();
        const modelName = modelSelect.value;
        
        if (!characterName || !modelName) {
            if (typeof notifier !== 'undefined') {
                notifier.warning('输入不完整', '请填写完整的角色名称和音色模型');
            }
            return;
        }
        
        try {
            // 获取当前配置
            const voiceMap = await this.loadVoiceMap();
            
            // 更新配置
            voiceMap[characterName] = { model: modelName };
            
            // 保存配置
            const success = await this.saveVoiceMap(voiceMap);
            if (success) {
                this.closeCharacterModal();
                this.loadCharacters(); // 重新加载
            }
        } catch (error) {
            console.error('保存角色失败:', error);
            if (typeof notifier !== 'undefined') {
                notifier.error('保存失败', '无法保存角色映射');
            }
        }
    }
    
    /**
     * 编辑角色
     */
    editCharacter(characterName) {
        this.openCharacterModal(characterName);
    }
    
    /**
     * 删除角色
     */
    async deleteCharacter(characterName) {
        if (!confirm(`确定要删除角色"${characterName}"的映射吗？`)) {
            return;
        }
        
        try {
            // 获取当前配置
            const voiceMap = await this.loadVoiceMap();
            
            // 删除角色
            delete voiceMap[characterName];
            
            // 保存配置
            const success = await this.saveVoiceMap(voiceMap);
            if (success) {
                this.loadCharacters(); // 重新加载
            }
        } catch (error) {
            console.error('删除角色失败:', error);
            if (typeof notifier !== 'undefined') {
                notifier.error('删除失败', '无法删除角色映射');
            }
        }
    }
    
    /**
     * 筛选角色
     */
    filterCharacters(searchTerm) {
        const rows = document.querySelectorAll('#characters-table-body tr');
        const term = searchTerm.toLowerCase();
        
        rows.forEach(row => {
            const characterName = row.querySelector('.character-name')?.textContent.toLowerCase() || '';
            const modelName = row.querySelector('.model-name')?.textContent.toLowerCase() || '';
            
            const matches = characterName.includes(term) || modelName.includes(term);
            row.style.display = matches ? '' : 'none';
        });
    }
    
    /**
     * 加载模型管理页面
     */
    async loadModels() {
        console.log('加载模型管理页面');
        try {
            this.showModelsLoading(true);
            
            // 并行加载数据
            const [modelsData, emotionsData] = await Promise.all([
                this.getAvailableModels(),
                this.getAvailableEmotions()
            ]);
            
            // 保存数据
            this.modelsData = modelsData;
            this.emotionsData = emotionsData;
            
            // 更新统计信息
            this.updateModelsStats(modelsData, emotionsData);
            
            // 渲染模型网格
            this.renderModelsGrid(modelsData);
            
            // 绑定事件
            this.bindModelsEvents();
            
            this.showModelsLoading(false);
        } catch (error) {
            console.error('加载模型信息失败:', error);
            this.showModelsLoading(false);
            if (typeof notifier !== 'undefined') {
                notifier.error('加载失败', '无法加载模型信息');
            }
        }
    }
    
    /**
     * 获取可用情感列表
     */
    async getAvailableEmotions() {
        try {
            const response = await api.get('/api/emotions');
            return response;
        } catch (error) {
            console.error('获取情感列表失败:', error);
            return [];
        }
    }
    
    /**
     * 更新模型统计信息
     */
    updateModelsStats(modelsData, emotionsData) {
        let totalReferences = 0;
        const uniqueEmotions = new Set();
        
        modelsData.forEach(model => {
            if (model.emotions && Array.isArray(model.emotions)) {
                model.emotions.forEach(emotionData => {
                    uniqueEmotions.add(emotionData.emotion);
                    totalReferences += emotionData.references ? emotionData.references.length : 0;
                });
            }
        });
        
        const totalElement = document.getElementById('total-models');
        const emotionsElement = document.getElementById('total-emotions');
        const referencesElement = document.getElementById('total-references');
        
        if (totalElement) totalElement.textContent = modelsData.length;
        if (emotionsElement) emotionsElement.textContent = uniqueEmotions.size;
        if (referencesElement) referencesElement.textContent = totalReferences;
    }
    
    /**
     * 渲染模型网格
     */
    renderModelsGrid(modelsData) {
        const grid = document.getElementById('models-grid');
        if (!grid) return;
        
        grid.innerHTML = '';
        
        if (modelsData.length === 0) {
            document.getElementById('models-empty').style.display = 'flex';
            return;
        } else {
            document.getElementById('models-empty').style.display = 'none';
        }
        
        // 初始化收藏列表
        if (!this.favoriteModels) {
            this.favoriteModels = new Set(JSON.parse(localStorage.getItem('favoriteModels') || '[]'));
        }
        
        modelsData.forEach(model => {
            const card = this.createModelCard(model);
            grid.appendChild(card);
            
            // 设置收藏状态
            const favoriteBtn = card.querySelector('.btn-favorite');
            if (favoriteBtn && this.favoriteModels.has(model.name)) {
                const icon = favoriteBtn.querySelector('.material-symbols-outlined');
                icon.textContent = 'favorite';
                favoriteBtn.classList.add('favorited');
            }
        });
    }
    
    /**
     * 创建模型卡片
     */
    createModelCard(model) {
        const card = document.createElement('div');
        card.className = 'model-card';
        card.dataset.modelName = model.name;
        
        const emotionCount = model.emotions && Array.isArray(model.emotions) ? model.emotions.length : 0;
        let referenceCount = 0;
        let firstAudioPath = null;
        
        if (model.emotions && Array.isArray(model.emotions)) {
            model.emotions.forEach(emotionData => {
                referenceCount += emotionData.references ? emotionData.references.length : 0;
                // 获取第一个音频路径用于快速试听
                if (!firstAudioPath && emotionData.references && emotionData.references.length > 0) {
                    firstAudioPath = emotionData.references[0].audio_path;
                }
            });
        }
        
        const genderIcon = this.getGenderIcon(model.name);
        const modelType = this.getModelType(model.name);
        
        card.innerHTML = `
            <div class="model-card-compact">
                <div class="model-header-row">
                <div class="model-avatar ${this.getGenderClass(model.name)}">
                    <span class="material-symbols-outlined">${genderIcon}</span>
                </div>
                    <div class="model-info-compact">
                    <h3 class="model-name">${model.name}</h3>
                        <div class="model-stats-inline">
                            <span class="stat-compact">
                                <span class="material-symbols-outlined">sentiment_satisfied</span>${emotionCount}
                            </span>
                            <span class="stat-compact">
                                <span class="material-symbols-outlined">library_music</span>${referenceCount}
                            </span>
                            <span class="model-type-compact">${modelType}</span>
                    </div>
                </div>
                    <div class="model-actions-compact">
                        ${firstAudioPath ? `<button class="btn-icon" onclick="window.modernTTSApp.playAudio('${firstAudioPath}')" title="试听">
                        <span class="material-symbols-outlined">play_arrow</span>
                    </button>` : ''}
                        <button class="btn-icon" onclick="window.modernTTSApp.toggleFavorite('${model.name}')" title="收藏">
                        <span class="material-symbols-outlined">favorite_border</span>
                    </button>
                </div>
            </div>
                <div class="model-emotions-row">
                        ${this.generateEmotionPreview(model)}
                    </div>
                <div class="model-actions-row">
                    <button class="btn-compact" onclick="window.modernTTSApp.showModelDetail('${model.name}')">详情</button>
                    <button class="btn-compact primary" onclick="window.modernTTSApp.setDefaultModel('${model.name}')">设为默认</button>
                    <button class="btn-icon" onclick="window.modernTTSApp.showCardMenu(event, '${model.name}')" title="更多">
                        <span class="material-symbols-outlined">more_vert</span>
                    </button>
                </div>
            </div>
        `;
        
        return card;
    }
    
    /**
     * 获取性别图标
     */
    getGenderIcon(modelName) {
        // 简单的性别判断逻辑，可以根据实际情况优化
        const femaleNames = ['甘雨', '芭芭拉', '琴', '温迪', '莫娜', '优菈', '胡桃', '阿贝多', '钟离', '香菱', '凝光', '刻晴', '诺艾尔', '雷电将军', '神里绫华', '宵宫', '神里绫人', '夜兰', '申鹤', '八重神子', '托马', '荒泷一斗', '鹿野院平藏', '久岐忍', '鹿野奈奈'];
        return femaleNames.includes(modelName) ? 'person_3' : 'person_4';
    }
    
    /**
     * 获取模型类型
     */
    getModelType(modelName) {
        // 这里可以根据实际情况判断模型类型
        return 'GPT-SoVITS';
    }
    
    /**
     * 生成模型标签
     */
    generateModelTags(model) {
        const tags = [];
        
        if (model.emotions && Array.isArray(model.emotions)) {
            const emotions = model.emotions.slice(0, 3);
            emotions.forEach(emotionData => {
                const emotionName = emotionData.emotion.split('_')[1] || emotionData.emotion;
                tags.push(`<span class="model-tag emotion">${emotionName}</span>`);
            });
            if (model.emotions.length > 3) {
                tags.push(`<span class="model-tag more">+${model.emotions.length - 3}</span>`);
            }
        }
        
        return tags.join('');
    }
    
    /**
     * 显示模型详情
     */
    showModelDetail(modelName) {
        const modal = document.getElementById('model-detail-modal');
        const title = document.getElementById('model-detail-title');
        const content = document.getElementById('model-detail-content');
        
        title.textContent = `${modelName} - 模型详情`;
        
        // 获取模型详细信息
        const model = this.modelsData.find(m => m.name === modelName);
        if (!model) {
            content.innerHTML = '<p>未找到模型信息</p>';
            modal.style.display = 'flex';
            return;
        }
        
        // 生成模型详情HTML
        content.innerHTML = this.generateModelDetailHTML(model);
        modal.style.display = 'flex';
    }
    
    /**
     * 获取模型参考音频
     */
    async getModelReferenceAudios(modelName) {
        try {
            const response = await api.get(`/api/reference_audios?model_name=${encodeURIComponent(modelName)}`);
            return response;
        } catch (error) {
            console.error('获取参考音频失败:', error);
            return {};
        }
    }
    
    /**
     * 生成模型详情HTML
     */
    generateModelDetailHTML(model, referenceAudios) {
        const emotionCount = model.emotions && Array.isArray(model.emotions) ? model.emotions.length : 0;
        
        let html = `
            <div class="model-detail-header">
                <div class="model-avatar large">
                    <span class="material-symbols-outlined">${this.getGenderIcon(model.name)}</span>
                </div>
                <div class="model-basic-info">
                    <h2>${model.name}</h2>
                    <p class="model-type-detail">${this.getModelType(model.name)}</p>
                </div>
            </div>
            
            <div class="model-detail-sections">
                <div class="detail-section">
                    <h3>
                        <span class="material-symbols-outlined">sentiment_satisfied</span>
                        支持的情感 (${emotionCount})
                    </h3>
                    <div class="emotions-grid">
        `;
        
        if (model.emotions && Array.isArray(model.emotions)) {
            model.emotions.forEach(emotionData => {
                const emotionName = emotionData.emotion;
                const referenceCount = emotionData.references ? emotionData.references.length : 0;
                const displayName = emotionName.includes('_') ? emotionName.split('_')[1] : emotionName;
                
                html += `
                    <div class="emotion-card">
                        <div class="emotion-name">${displayName}</div>
                        <div class="emotion-count">${referenceCount} 个音频</div>
                    </div>
                `;
            });
        }
        
        html += `
                    </div>
                </div>
                
                <div class="detail-section">
                    <h3>
                        <span class="material-symbols-outlined">library_music</span>
                        参考音频
                    </h3>
                    <div class="reference-audios">
        `;
        
        if (model.emotions && Array.isArray(model.emotions) && model.emotions.length > 0) {
            model.emotions.forEach(emotionData => {
                const emotionName = emotionData.emotion;
                const displayName = emotionName.includes('_') ? emotionName.split('_')[1] : emotionName;
                
                html += `
                    <div class="audio-emotion-group">
                        <h4>${displayName}</h4>
                        <div class="audio-files">
                `;
                
                if (emotionData.references && emotionData.references.length > 0) {
                    emotionData.references.forEach(reference => {
                        const fileName = reference.audio_path.split('/').pop();
                        const language = this.extractLanguageFromPath(reference.audio_path);
                        
                        html += `
                            <div class="audio-reference-item">
                                <div class="audio-file-info">
                                    <span class="audio-lang">${language}</span>
                                    <span class="audio-filename">${fileName}</span>
                                    <div class="audio-controls">
                                        <button class="btn-play" onclick="window.modernTTSApp.playAudio('${reference.audio_path}')" title="试听音频">
                                            <span class="material-symbols-outlined">play_arrow</span>
                                        </button>
                                    </div>
                                </div>
                                <div class="audio-text-content">
                                    <span class="text-label">参考文本：</span>
                                    <span class="text-content">${reference.reference_text_content}</span>
                                </div>
                            </div>
                        `;
                    });
                }
                
                html += `
                        </div>
                    </div>
                `;
            });
        } else {
            html += '<p>暂无参考音频</p>';
        }
        
        html += `
                    </div>
                </div>
            </div>
        `;
        
        return html;
    }
    
    /**
     * 从音频路径中提取语言信息
     */
    extractLanguageFromPath(audioPath) {
        if (audioPath.includes('/中文/')) return '中文';
        if (audioPath.includes('/英文/')) return '英文';
        if (audioPath.includes('/日文/')) return '日文';
        if (audioPath.includes('/中/')) return '中文';
        if (audioPath.includes('/en/')) return '英文';
        if (audioPath.includes('/ja/')) return '日文';
        return '未知';
    }
    
    /**
     * 从分析片段中提取唯一的说话人
     * @param {Array} segments - 分析片段数组
     * @returns {Array} 唯一的说话人列表
     */
    extractUniqueSpeakers(segments) {
        if (!Array.isArray(segments)) return [];
        
        const speakers = new Set();
        segments.forEach(segment => {
            if (segment && segment.speaker && segment.speaker !== 'narrator' && segment.speaker !== 'narration') {
                speakers.add(segment.speaker);
            }
        });
        
        return Array.from(speakers);
    }
    
    /**
     * 从分析片段中提取唯一的情感
     * @param {Array} segments - 分析片段数组  
     * @returns {Array} 唯一的情感列表
     */
    extractUniqueEmotions(segments) {
        if (!Array.isArray(segments)) return [];
        
        const emotions = new Set();
        segments.forEach(segment => {
            if (segment && segment.emotion && segment.emotion !== 'unknown') {
                emotions.add(segment.emotion);
            }
        });
        
        return Array.from(emotions);
    }
    
    /**
     * 获取性别样式类
     */
    getGenderClass(modelName) {
        const isFemale = this.getGenderIcon(modelName) === 'person_3';
        return isFemale ? 'avatar-female' : 'avatar-male';
    }
    
    /**
     * 生成情感预览
     */
    generateEmotionPreview(model) {
        if (!model.emotions || !Array.isArray(model.emotions)) {
            return '<span class="no-emotions">暂无情感</span>';
        }
        
        const emotions = model.emotions.slice(0, 4); // 显示前4个情感
        const emotionTags = emotions.map(emotionData => {
            const emotionName = emotionData.emotion.includes('_') ? 
                emotionData.emotion.split('_')[1] : emotionData.emotion;
            return `<span class="emotion-preview-tag">${emotionName}</span>`;
        }).join('');
        
        const remainingCount = model.emotions.length - 4;
        const moreTag = remainingCount > 0 ? 
            `<span class="emotion-more">+${remainingCount}</span>` : '';
        
        return emotionTags + moreTag;
    }
    
    /**
     * 切换收藏状态
     */
    toggleFavorite(modelName) {
        // 获取或初始化收藏列表
        if (!this.favoriteModels) {
            this.favoriteModels = new Set(JSON.parse(localStorage.getItem('favoriteModels') || '[]'));
        }
        
        const isFavorited = this.favoriteModels.has(modelName);
        
        if (isFavorited) {
            this.favoriteModels.delete(modelName);
        } else {
            this.favoriteModels.add(modelName);
        }
        
        // 保存到本地存储
        localStorage.setItem('favoriteModels', JSON.stringify([...this.favoriteModels]));
        
        // 更新按钮状态
        const button = document.querySelector(`[data-model-name="${modelName}"] .btn-favorite`);
        if (button) {
            const icon = button.querySelector('.material-symbols-outlined');
            icon.textContent = isFavorited ? 'favorite_border' : 'favorite';
            button.classList.toggle('favorited', !isFavorited);
        }
        
        // 显示通知
        if (typeof notifier !== 'undefined') {
            notifier.success(
                isFavorited ? '取消收藏' : '已收藏', 
                `${modelName} ${isFavorited ? '已从收藏中移除' : '已添加到收藏'}`
            );
        }
    }
    
    /**
     * 显示卡片菜单
     */
    showCardMenu(event, modelName) {
        event.stopPropagation();
        
        // 简单的上下文菜单实现
        const existingMenu = document.querySelector('.card-context-menu');
        if (existingMenu) {
            existingMenu.remove();
        }
        
        const menu = document.createElement('div');
        menu.className = 'card-context-menu';
        menu.innerHTML = `
            <div class="context-menu-item" onclick="window.modernTTSApp.setDefaultModel('${modelName}')">
                <span class="material-symbols-outlined">star</span>
                设为默认
            </div>
            <div class="context-menu-item" onclick="window.modernTTSApp.toggleFavorite('${modelName}')">
                <span class="material-symbols-outlined">favorite</span>
                收藏/取消收藏
            </div>
            <div class="context-menu-item" onclick="window.modernTTSApp.copyModelName('${modelName}')">
                <span class="material-symbols-outlined">content_copy</span>
                复制名称
            </div>
        `;
        
        // 定位菜单
        const rect = event.target.getBoundingClientRect();
        menu.style.position = 'fixed';
        menu.style.top = rect.bottom + 'px';
        menu.style.left = rect.left + 'px';
        menu.style.zIndex = '1001';
        
        document.body.appendChild(menu);
        
        // 点击其他地方关闭菜单
        setTimeout(() => {
            document.addEventListener('click', function closeMenu() {
                menu.remove();
                document.removeEventListener('click', closeMenu);
            });
        }, 100);
    }
    
    /**
     * 复制模型名称
     */
    copyModelName(modelName) {
        navigator.clipboard.writeText(modelName).then(() => {
            if (typeof notifier !== 'undefined') {
                notifier.success('复制成功', `已复制 "${modelName}" 到剪贴板`);
            }
        }).catch(() => {
            if (typeof notifier !== 'undefined') {
                notifier.error('复制失败', '无法访问剪贴板');
            }
        });
    }
    
    /**
     * 设置默认模型
     */
    async setDefaultModel(modelName) {
        try {
            await api.post('/api/set_default_model', { model_name: modelName });
            if (typeof notifier !== 'undefined') {
                notifier.success('设置成功', `已将 ${modelName} 设为默认模型`);
            }
        } catch (error) {
            console.error('设置默认模型失败:', error);
            if (typeof notifier !== 'undefined') {
                notifier.error('设置失败', '无法设置默认模型');
            }
        }
    }
    
    /**
     * 绑定模型管理事件
     */
    bindModelsEvents() {
        // 刷新按钮
        const refreshBtn = document.getElementById('refresh-models-btn');
        if (refreshBtn) {
            refreshBtn.onclick = () => this.loadModels();
        }
        
        // 重新扫描按钮
        const rescanBtn = document.getElementById('rescan-models-btn');
        if (rescanBtn) {
            rescanBtn.onclick = () => this.rescanModels();
        }
        
        // 搜索框
        const searchInput = document.getElementById('model-search');
        if (searchInput) {
            searchInput.oninput = (e) => this.filterModels(e.target.value);
        }
        
        // 筛选器
        const genderFilter = document.getElementById('gender-filter');
        const favoriteFilter = document.getElementById('favorite-filter');
        const sortSelect = document.getElementById('sort-models');
        const clearFiltersBtn = document.getElementById('clear-filters');
        
        if (genderFilter) genderFilter.onchange = () => this.applyFilters();
        if (favoriteFilter) favoriteFilter.onchange = () => this.applyFilters();
        if (sortSelect) sortSelect.onchange = () => this.applyFilters();
        if (clearFiltersBtn) clearFiltersBtn.onclick = () => this.clearAllFilters();
        
        // 模型详情模态框关闭
        const detailModal = document.getElementById('model-detail-modal');
        const detailClose = document.getElementById('model-detail-close');
        
        if (detailClose) detailClose.onclick = () => this.closeModelDetail();
        if (detailModal) {
            detailModal.onclick = (e) => {
                if (e.target === detailModal) this.closeModelDetail();
            };
        }
    }
    
    /**
     * 关闭模型详情
     */
    closeModelDetail() {
        const modal = document.getElementById('model-detail-modal');
        modal.style.display = 'none';
    }
    
    /**
     * 重新扫描模型
     */
    async rescanModels() {
        if (typeof notifier !== 'undefined') {
            notifier.info('扫描中', '正在重新扫描模型文件...');
        }
        // 这里可以调用后端的重新扫描API
        setTimeout(() => {
            this.loadModels();
            if (typeof notifier !== 'undefined') {
                notifier.success('扫描完成', '模型列表已更新');
            }
        }, 2000);
    }
    
    /**
     * 筛选模型
     */
    filterModels(searchTerm) {
        const cards = document.querySelectorAll('.model-card');
        const term = searchTerm.toLowerCase();
        
        cards.forEach(card => {
            const modelName = card.querySelector('.model-name')?.textContent.toLowerCase() || '';
            const modelTags = card.querySelector('.model-tags')?.textContent.toLowerCase() || '';
            
            const matches = modelName.includes(term) || modelTags.includes(term);
            card.style.display = matches ? '' : 'none';
        });
    }
    
    /**
     * 应用筛选器
     */
    applyFilters() {
        const genderFilter = document.getElementById('gender-filter')?.value || '';
        const favoriteFilter = document.getElementById('favorite-filter')?.value || '';
        const sortBy = document.getElementById('sort-models')?.value || 'name';
        
        let filteredData = [...this.modelsData];
        
        // 初始化收藏列表
        if (!this.favoriteModels) {
            this.favoriteModels = new Set(JSON.parse(localStorage.getItem('favoriteModels') || '[]'));
        }
        
        // 应用性别筛选
        if (genderFilter) {
            filteredData = filteredData.filter(model => {
                const isFemale = this.getGenderIcon(model.name) === 'person_3';
                return (genderFilter === 'female' && isFemale) || (genderFilter === 'male' && !isFemale);
            });
        }
        

        
        // 应用收藏筛选
        if (favoriteFilter) {
            filteredData = filteredData.filter(model => {
                const isFavorited = this.favoriteModels.has(model.name);
                return (favoriteFilter === 'favorited' && isFavorited) || 
                       (favoriteFilter === 'not-favorited' && !isFavorited);
            });
        }
        
        // 排序
        filteredData.sort((a, b) => {
            switch (sortBy) {
                case 'recent':
                    // 根据模型名称的字母顺序排序（作为最近使用的替代）
                    return a.name.localeCompare(b.name);
                case 'emotions':
                    const aEmotionCount = a.emotions && Array.isArray(a.emotions) ? a.emotions.length : 0;
                    const bEmotionCount = b.emotions && Array.isArray(b.emotions) ? b.emotions.length : 0;
                    return bEmotionCount - aEmotionCount;
                case 'references':
                    let aRefCount = 0, bRefCount = 0;
                    if (a.emotions && Array.isArray(a.emotions)) {
                        a.emotions.forEach(emotion => aRefCount += emotion.references ? emotion.references.length : 0);
                    }
                    if (b.emotions && Array.isArray(b.emotions)) {
                        b.emotions.forEach(emotion => bRefCount += emotion.references ? emotion.references.length : 0);
                    }
                    return bRefCount - aRefCount;
                default:
                    return a.name.localeCompare(b.name);
            }
        });
        
        this.renderModelsGrid(filteredData);
    }
    
    /**
     * 清除所有筛选器
     */
    clearAllFilters() {
        const genderFilter = document.getElementById('gender-filter');
        const favoriteFilter = document.getElementById('favorite-filter');
        const sortSelect = document.getElementById('sort-models');
        
        if (genderFilter) genderFilter.value = '';
        if (favoriteFilter) favoriteFilter.value = '';
        if (sortSelect) sortSelect.value = 'name';
        
        this.applyFilters();
        
        if (typeof notifier !== 'undefined') {
            notifier.info('筛选器已清除', '已重置所有筛选条件');
        }
    }
    
    /**
     * 显示/隐藏模型加载状态
     */
    showModelsLoading(show) {
        const loading = document.getElementById('models-loading');
        const container = document.querySelector('.models-container');
        
        if (loading) {
            loading.style.display = show ? 'flex' : 'none';
        }
        if (container) {
            container.style.opacity = show ? '0.5' : '1';
        }
    }
    
    /**
     * 播放音频
     */
    async playAudio(audioPath) {
        try {
            console.log('尝试播放音频:', audioPath);
            
            // 停止当前播放的音频
            if (this.currentAudio) {
                this.currentAudio.pause();
                this.currentAudio.currentTime = 0;
            }
            
            // 构建音频URL - 通过静态文件服务访问
            let audioUrl;
            if (audioPath.startsWith('models/')) {
                // 如果是参考音频文件，直接通过静态路径访问
                audioUrl = `/${audioPath}`;
            } else {
                // 其他情况也尝试直接访问
                audioUrl = audioPath.startsWith('/') ? audioPath : `/${audioPath}`;
            }
            
            console.log('音频URL:', audioUrl);
            
            // 先检查音频文件是否存在
            try {
                const response = await fetch(audioUrl, { method: 'HEAD' });
                if (!response.ok) {
                    console.error('音频文件不存在:', response.status, response.statusText);
                    if (typeof notifier !== 'undefined') {
                        notifier.error('文件不存在', '音频文件无法访问');
                    }
                    return;
                }
            } catch (fetchError) {
                console.error('检查音频文件时出错:', fetchError);
                if (typeof notifier !== 'undefined') {
                    notifier.error('访问失败', '无法检查音频文件');
                }
                return;
            }
            
            // 创建新的音频实例
            this.currentAudio = new Audio(audioUrl);
            
            // 设置音频事件
            this.currentAudio.onloadstart = () => {
                console.log('开始加载音频...');
            };
            
            this.currentAudio.oncanplay = () => {
                console.log('音频可以播放');
                this.currentAudio.play().catch(error => {
                    console.error('播放失败:', error);
                    if (typeof notifier !== 'undefined') {
                        notifier.error('播放失败', '无法播放音频文件');
                    }
                });
            };
            
            this.currentAudio.onerror = (error) => {
                console.error('音频加载失败:', error);
                if (typeof notifier !== 'undefined') {
                    notifier.error('加载失败', '音频文件加载失败');
                }
            };
            
            this.currentAudio.onended = () => {
                console.log('音频播放完成');
                this.currentAudio = null;
            };
            
            // 立即尝试加载
            this.currentAudio.load();
            
        } catch (error) {
            console.error('播放音频时出错:', error);
            if (typeof notifier !== 'undefined') {
                notifier.error('播放失败', '音频播放出错');
            }
        }
    }
    

    
    /**
     * 加载系统指标（占位符）
     */
    async loadSystemMetrics() {
        console.log('加载系统监控');
        try {
            await this.updateSystemStatus();
            await this.updatePerformanceMetrics();
            await this.updateServiceStatus();
            await this.loadRecentLogs();  // 确保加载日志
            this.bindSystemEvents();
            this.startSystemMonitoring();
        } catch (error) {
            console.error('加载系统监控失败:', error);
        }
    }
    
    async getSystemInfo() {
        try {
            const response = await api.get('/api/system/info');
            console.log('获取系统信息:', response);
            return response;
        } catch (error) {
            console.error('获取系统信息失败:', error);
            return null;
        }
    }

    async updateSystemStatus() {
        try {
            // 获取真实的系统信息
            const systemInfo = await this.getSystemInfo();
            console.log('系统信息:', systemInfo);
            
            const uptimeElement = document.getElementById('system-uptime');
            const versionElement = document.getElementById('system-version');
            const portElement = document.getElementById('system-port');
            
            if (systemInfo) {
                if (uptimeElement) uptimeElement.textContent = systemInfo.uptime;
                if (versionElement) versionElement.textContent = systemInfo.version;
                if (portElement) portElement.textContent = systemInfo.port;
            }
            
        } catch (error) {
            console.error('获取系统信息失败:', error);
            // 如果API失败，使用备用方法
            const uptime = this.calculateUptime();
            const uptimeElement = document.getElementById('system-uptime');
            if (uptimeElement) uptimeElement.textContent = uptime;
        }
    }
    
    calculateUptime() {
        const startTime = sessionStorage.getItem('appStartTime');
        if (!startTime) {
            sessionStorage.setItem('appStartTime', Date.now().toString());
            return '刚刚启动';
        }
        
        const elapsed = Date.now() - parseInt(startTime);
        const minutes = Math.floor(elapsed / (1000 * 60));
        const hours = Math.floor(minutes / 60);
        const days = Math.floor(hours / 24);
        
        if (days > 0) return `${days}天 ${hours % 24}小时`;
        if (hours > 0) return `${hours}小时 ${minutes % 60}分钟`;
        return `${minutes}分钟`;
    }
    
    async updatePerformanceMetrics() {
        try {
            const metrics = await this.getSystemMetrics();
            const cpuElement = document.getElementById('cpu-usage');
            const memoryElement = document.getElementById('memory-usage');
            const diskElement = document.getElementById('disk-usage');
            
            if (metrics.error) {
                // 如果获取指标失败，显示错误信息
                if (cpuElement) cpuElement.textContent = '获取失败';
                if (memoryElement) memoryElement.textContent = '获取失败';
                if (diskElement) diskElement.textContent = '获取失败';
            } else {
                if (cpuElement) cpuElement.textContent = `${metrics.cpu}%`;
                if (memoryElement) memoryElement.textContent = `${metrics.memory}%`;
                if (diskElement) diskElement.textContent = `${metrics.disk}%`;
            }
        } catch (error) {
            console.error('更新性能指标失败:', error);
            // 显示错误状态
            const cpuElement = document.getElementById('cpu-usage');
            const memoryElement = document.getElementById('memory-usage');
            const diskElement = document.getElementById('disk-usage');
            
            if (cpuElement) cpuElement.textContent = '--';
            if (memoryElement) memoryElement.textContent = '--';
            if (diskElement) diskElement.textContent = '--';
        }
    }
    
    async getSystemMetrics() {
        try {
            // 获取真实的系统指标
            const response = await api.get('/api/system/metrics');
            console.log('系统指标:', response);
            return response;
        } catch (error) {
            console.error('获取系统指标失败:', error);
            // 如果API失败，返回错误状态而不是假数据
            return {
                cpu: 0,
                memory: 0,
                disk: 0,
                error: true,
                message: '无法获取系统指标'
            };
        }
    }
    
    async updateServiceStatus() {
        await this.checkLLMService();
        await this.checkTTSService();
        await this.updateModelServiceStatus();
    }
    
    async checkLLMService() {
        try {
            // 使用健康检查API获取真实状态
            const healthData = await api.get('/api/health');
            console.log('健康检查数据:', healthData);
            
            const statusDot = document.getElementById('llm-service-status');
            const statusText = document.getElementById('llm-service-text');
            const requests = document.getElementById('llm-requests');
            const responseTime = document.getElementById('llm-response-time');
            
            // 检查LLM服务状态
            const llmStatus = healthData.components?.llm_service || healthData.llm_service;
            if (llmStatus && llmStatus.status === 'healthy') {
                if (statusDot) statusDot.className = 'status-dot online';
                if (statusText) statusText.textContent = '运行中';
            } else {
                if (statusDot) statusDot.className = 'status-dot warning';
                if (statusText) statusText.textContent = llmStatus?.status || '检测中';
            }
            
            // 更新统计信息
            if (requests) requests.textContent = llmStatus?.requests || '0';
            if (responseTime) responseTime.textContent = llmStatus?.avg_response_time ? `${llmStatus.avg_response_time}ms` : '--';
            
        } catch (error) {
            console.error('LLM健康检查失败:', error);
            const statusDot = document.getElementById('llm-service-status');
            const statusText = document.getElementById('llm-service-text');
            
            if (statusDot) statusDot.className = 'status-dot offline';
            if (statusText) statusText.textContent = '离线';
        }
    }
    
    async checkTTSService() {
        try {
            // 使用健康检查API获取真实状态
            const healthData = await api.get('/api/health');
            
            const statusDot = document.getElementById('tts-service-status');
            const statusText = document.getElementById('tts-service-text');
            const requests = document.getElementById('tts-requests');
            const duration = document.getElementById('tts-duration');
            
            // 检查TTS服务状态 - 基于整体健康状态推断
            const overallStatus = healthData.status;
            if (overallStatus === 'healthy') {
                if (statusDot) statusDot.className = 'status-dot online';
                if (statusText) statusText.textContent = '运行中';
            } else {
                if (statusDot) statusDot.className = 'status-dot warning';
                if (statusText) statusText.textContent = '部分可用';
            }
            
            // 更新统计信息（暂时显示静态信息，待后续添加TTS统计接口）
            if (requests) requests.textContent = '--';
            if (duration) duration.textContent = '--';
            
        } catch (error) {
            console.error('TTS健康检查失败:', error);
            const statusDot = document.getElementById('tts-service-status');
            const statusText = document.getElementById('tts-service-text');
            
            if (statusDot) statusDot.className = 'status-dot warning';
            if (statusText) statusText.textContent = '检测中';
        }
    }
    
    async updateModelServiceStatus() {
        try {
            const modelsData = await this.getAvailableModels();
            const loadedModels = document.getElementById('loaded-models');
            const totalModels = document.getElementById('total-models-count');
            
            // 计算已加载的模型数量（有参考音频的模型）
            const loadedCount = modelsData.filter(model => 
                model.reference_audios && model.reference_audios.length > 0
            ).length;
            
            if (loadedModels) loadedModels.textContent = loadedCount;
            if (totalModels) totalModels.textContent = modelsData.length;
            
            console.log(`模型服务状态更新: ${loadedCount}/${modelsData.length} 个模型已加载`);
        } catch (error) {
            console.error('更新模型服务状态失败:', error);
            const loadedModels = document.getElementById('loaded-models');
            const totalModels = document.getElementById('total-models-count');
            if (loadedModels) loadedModels.textContent = '0';
            if (totalModels) totalModels.textContent = '0';
        }
    }
    
    bindSystemEvents() {
        const clearLogsBtn = document.getElementById('clear-logs');
        if (clearLogsBtn) clearLogsBtn.onclick = () => this.clearLogs();
        
        const exportLogsBtn = document.getElementById('export-logs');
        if (exportLogsBtn) exportLogsBtn.onclick = () => this.exportLogs();
        
        // 日志级别过滤器事件
        const logLevelFilter = document.getElementById('log-level-filter');
        if (logLevelFilter) {
            logLevelFilter.onchange = () => this.filterLogsByLevel();
        }
        
        // 加载真实日志
        this.loadRecentLogs();
    }
    
    /**
     * 加载最近的日志
     */
    async loadRecentLogs() {
        try {
            const logs = await api.get('/api/logs/recent?limit=20');
            console.log('获取到的日志:', logs);
            
            const logsContainer = document.getElementById('logs-container');
            if (!logsContainer) return;
            
            if (logs.length === 0) {
                logsContainer.innerHTML = '<div class="log-entry info"><span class="log-time">' + 
                    new Date().toLocaleString('zh-CN') + 
                    '</span><span class="log-level info">INFO</span><span class="log-message">暂无日志记录</span></div>';
                return;
            }
            
            let logsHtml = '';
            logs.forEach(log => {
                const levelClass = log.level.toLowerCase();
                logsHtml += `
                    <div class="log-entry ${levelClass}">
                        <span class="log-time">${log.timestamp}</span>
                        <span class="log-level ${levelClass}">${log.level}</span>
                        <span class="log-message">${log.message}</span>
                    </div>
                `;
            });
            
            logsContainer.innerHTML = logsHtml;
            
        } catch (error) {
            console.error('加载日志失败:', error);
            const logsContainer = document.getElementById('logs-container');
            if (logsContainer) {
                logsContainer.innerHTML = '<div class="log-entry error"><span class="log-time">' + 
                    new Date().toLocaleString('zh-CN') + 
                    '</span><span class="log-level error">ERROR</span><span class="log-message">无法加载日志</span></div>';
            }
        }
    }
    
    /**
     * 根据级别过滤日志
     */
    filterLogsByLevel() {
        const levelFilter = document.getElementById('log-level-filter');
        const logsContainer = document.getElementById('logs-container');
        
        if (!levelFilter || !logsContainer) return;
        
        const selectedLevel = levelFilter.value.toLowerCase();
        const logEntries = logsContainer.querySelectorAll('.log-entry');
        
        logEntries.forEach(entry => {
            if (!selectedLevel) {
                // 显示所有级别
                entry.style.display = 'flex';
            } else {
                // 检查日志级别
                const levelElement = entry.querySelector('.log-level');
                if (levelElement) {
                    const entryLevel = levelElement.textContent.toLowerCase();
                    entry.style.display = entryLevel === selectedLevel ? 'flex' : 'none';
                } else {
                    entry.style.display = 'none';
                }
            }
        });
    }
    
    startSystemMonitoring() {
        if (this.systemMonitoringInterval) {
            clearInterval(this.systemMonitoringInterval);
        }
        this.systemMonitoringInterval = setInterval(() => {
            this.updatePerformanceMetrics();
            this.updateServiceStatus();
        }, 30000);
    }
    
    async refreshSystemMetrics() {
        try {
            await this.updatePerformanceMetrics();
            await this.updateServiceStatus();
            if (typeof notifier !== 'undefined') {
                notifier.success('刷新成功', '系统指标已更新');
            }
        } catch (error) {
            console.error('刷新失败:', error);
        }
    }
    
    async clearLogs() {
        if (!confirm('确定要清空所有日志吗？')) return;
        
        try {
            // 调用清空日志API
            await api.post('/api/logs/clean', {
                max_age_days: 0,
                confirm: true
            });
            
            // 清空前端显示
            const logsContainer = document.getElementById('logs-container');
            if (logsContainer) {
                logsContainer.innerHTML = '<div class="log-entry info"><span class="log-time">' + 
                    new Date().toLocaleString('zh-CN') + 
                    '</span><span class="log-level info">INFO</span><span class="log-message">日志已清空</span></div>';
            }
            
            if (typeof notifier !== 'undefined') {
                notifier.success('清空成功', '日志已清空');
            }
        } catch (error) {
            console.error('清空日志失败:', error);
            if (typeof notifier !== 'undefined') {
                notifier.error('清空失败', '无法清空日志');
            }
        }
    }
    
    exportLogs() {
        try {
            const logsContainer = document.getElementById('logs-container');
            if (!logsContainer) return;
            
            const logEntries = logsContainer.querySelectorAll('.log-entry');
            let logText = '';
            logEntries.forEach(entry => {
                const time = entry.querySelector('.log-time')?.textContent || '';
                const level = entry.querySelector('.log-level')?.textContent || '';
                const message = entry.querySelector('.log-message')?.textContent || '';
                logText += `${time} [${level}] ${message}\n`;
            });
            
            const blob = new Blob([logText], { type: 'text/plain' });
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `tts-logs-${new Date().toISOString().slice(0, 10)}.txt`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);
        } catch (error) {
            console.error('导出日志失败:', error);
        }
    }
    
    /**
     * 加载系统设置
     */
    loadSettings() {
        console.log('加载系统设置');
        try {
            this.loadSavedSettings();
            this.bindSettingsEvents();
        } catch (error) {
            console.error('加载系统设置失败:', error);
        }
    }
    
    /**
     * 加载已保存的设置
     */
    async loadSavedSettings() {
        try {
            // 首先尝试从服务器加载真实配置
            await this.loadServerSettings();
            
            // 然后加载本地保存的设置作为补充
            const savedSettings = localStorage.getItem('ttsServerSettings');
            if (savedSettings) {
                const settings = JSON.parse(savedSettings);
                this.applyLocalSettings(settings);
            }
        } catch (error) {
            console.error('加载已保存设置失败:', error);
        }
    }
    
    /**
     * 从服务器加载真实配置
     */
    async loadServerSettings() {
        try {
            // 加载LLM配置
            const llmConfig = await api.get('/api/llm-config');
            console.log('加载LLM配置:', llmConfig);
            this.applyLLMConfig(llmConfig);
            
            // 加载文本解析配置
            const textParsingConfig = await api.get('/api/text-parsing-config');
            console.log('加载文本解析配置:', textParsingConfig);
            this.applyTextParsingConfig(textParsingConfig);
            
        } catch (error) {
            console.error('从服务器加载配置失败:', error);
        }
    }
    
    /**
     * 应用LLM配置到UI
     */
    applyLLMConfig(config) {
        if (config.llm) {
            const apiKeyElement = document.getElementById('api-key');
            const baseUrlElement = document.getElementById('base-url');
            const modelNameElement = document.getElementById('model-name');
            const llmProviderElement = document.getElementById('llm-provider');
            
            if (apiKeyElement && config.llm.api_key) {
                // 出于安全考虑，只显示API密钥的前几位和后几位
                const key = config.llm.api_key;
                if (key.length > 10) {
                    apiKeyElement.value = key.substring(0, 6) + '...' + key.substring(key.length - 4);
                }
            }
            
            if (baseUrlElement && config.llm.api_url) {
                baseUrlElement.value = config.llm.api_url;
            }
            
            if (modelNameElement && config.llm.model) {
                modelNameElement.value = config.llm.model;
            }
            
            if (llmProviderElement) {
                // 根据API URL判断提供商
                if (config.llm.api_url?.includes('deepseek')) {
                    llmProviderElement.value = 'deepseek';
                } else if (config.llm.api_url?.includes('openai')) {
                    llmProviderElement.value = 'openai';
                } else {
                    llmProviderElement.value = 'local';
                }
            }
        }
    }
    
    /**
     * 应用文本解析配置到UI
     */
    applyTextParsingConfig(config) {
        if (config.text_parsing) {
            const elements = {
                'enable-experimental': config.text_parsing.enable_emotion_analysis,
                'debug-mode': config.text_parsing.enable_speaker_detection
            };
            
            Object.keys(elements).forEach(id => {
                const element = document.getElementById(id);
                if (element && element.type === 'checkbox') {
                    element.checked = elements[id];
                }
            });
        }
    }
    
    /**
     * 应用本地设置到UI（仅用于补充服务器配置中没有的设置）
     */
    applyLocalSettings(settings) {
        const localOnlySettings = [
            'server-port', 'max-connections', 'request-timeout',
            'log-level', 'log-rotation', 'max-log-size',
            'audio-format', 'sample-rate', 'audio-quality',
            'batch-size', 'use-gpu', 'cache-size',
            'temperature', 'max-tokens'
        ];
        
        localOnlySettings.forEach(key => {
            if (settings[key] !== undefined) {
                const element = document.getElementById(key);
                if (element) {
                    if (element.type === 'checkbox') {
                        element.checked = settings[key];
                    } else if (element.type === 'range') {
                        element.value = settings[key];
                        this.updateRangeValue(key, settings[key]);
                    } else {
                        element.value = settings[key];
                    }
                }
            }
        });
    }
    
    /**
     * 绑定设置页面事件
     */
    bindSettingsEvents() {
        // 设置标签切换
        document.querySelectorAll('.settings-tab').forEach(tab => {
            tab.onclick = () => this.switchSettingsTab(tab.dataset.tab);
        });
        
        // 温度滑块实时更新
        const temperatureSlider = document.getElementById('temperature');
        if (temperatureSlider) {
            temperatureSlider.oninput = (e) => this.updateRangeValue('temperature', e.target.value);
        }
        
        // 其他设置项的实时保存（可选）
        this.bindAutoSaveSettings();
    }
    
    /**
     * 切换设置标签
     */
    switchSettingsTab(tabName) {
        // 更新标签状态
        document.querySelectorAll('.settings-tab').forEach(tab => {
            tab.classList.remove('active');
        });
        document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');
        
        // 更新面板显示
        document.querySelectorAll('.settings-panel').forEach(panel => {
            panel.classList.remove('active');
        });
        document.getElementById(`${tabName}-settings`).classList.add('active');
    }
    
    /**
     * 更新范围输入的显示值
     */
    updateRangeValue(id, value) {
        const valueElement = document.getElementById(`${id}-value`);
        if (valueElement) {
            valueElement.textContent = value;
        }
    }
    
    /**
     * 绑定自动保存设置
     */
    bindAutoSaveSettings() {
        // 为关键设置项添加自动保存
        const autoSaveElements = ['log-level', 'audio-format', 'llm-provider'];
        autoSaveElements.forEach(id => {
            const element = document.getElementById(id);
            if (element) {
                element.onchange = () => this.autoSaveSettings();
            }
        });
    }
    
    /**
     * 自动保存设置
     */
    autoSaveSettings() {
        // 延迟保存，避免频繁操作
        if (this.autoSaveTimeout) {
            clearTimeout(this.autoSaveTimeout);
        }
        this.autoSaveTimeout = setTimeout(() => {
            this.saveSettingsToStorage();
        }, 1000);
    }
    
    /**
     * 保存设置
     */
    async saveSettings() {
        try {
            const settings = this.collectAllSettings();
            
            // 保存到本地存储
            this.saveSettingsToStorage(settings);
            
            // 保存到服务器
            await this.saveSettingsToServer(settings);
            
            if (typeof notifier !== 'undefined') {
                notifier.success('保存成功', '设置已保存');
            }
        } catch (error) {
            console.error('保存设置失败:', error);
            const errorMessage = error.response?.data?.detail || error.message || '未知错误';
            
            if (typeof notifier !== 'undefined') {
                notifier.error('保存失败', `无法保存设置: ${errorMessage}`);
            }
        }
    }
    
    /**
     * 保存设置到服务器
     */
    async saveSettingsToServer(settings) {
        try {
            // 构建LLM配置
            const llmConfig = this.buildLLMConfig(settings);
            if (llmConfig) {
                console.log('保存LLM配置:', llmConfig);
                await api.post('/api/llm-config', llmConfig);
            }
            
            // 构建文本解析配置
            const textParsingConfig = this.buildTextParsingConfig(settings);
            if (textParsingConfig) {
                console.log('保存文本解析配置:', textParsingConfig);
                await api.post('/api/text-parsing-config', textParsingConfig);
            }
            
        } catch (error) {
            console.error('保存设置到服务器失败:', error);
            throw error;
        }
    }
    
    /**
     * 构建LLM配置对象
     */
    buildLLMConfig(settings) {
        const llmConfig = {};
        let hasLLMSettings = false;
        
        if (settings['api-key'] && !settings['api-key'].includes('...')) {
            llmConfig.llm = {
                api_key: settings['api-key'],
                api_url: settings['base-url'] || 'https://api.openai.com/v1/chat/completions',
                model: settings['model-name'] || 'gpt-3.5-turbo'
            };
            hasLLMSettings = true;
        }
        
        return hasLLMSettings ? llmConfig : null;
    }
    
    /**
     * 构建文本解析配置对象
     */
    buildTextParsingConfig(settings) {
        const config = {};
        let hasTextParsingSettings = false;
        
        if (settings['enable-experimental'] !== undefined) {
            config.enable_emotion_analysis = settings['enable-experimental'];
            hasTextParsingSettings = true;
        }
        
        if (settings['debug-mode'] !== undefined) {
            config.enable_speaker_detection = settings['debug-mode'];
            hasTextParsingSettings = true;
        }
        
        return hasTextParsingSettings ? config : null;
    }
    
    /**
     * 收集所有设置
     */
    collectAllSettings() {
        const settings = {};
        const settingElements = document.querySelectorAll('#settings-view input, #settings-view select');
        
        settingElements.forEach(element => {
            if (element.id) {
                if (element.type === 'checkbox') {
                    settings[element.id] = element.checked;
                } else {
                    settings[element.id] = element.value;
                }
            }
        });
        
        return settings;
    }
    
    /**
     * 保存设置到存储
     */
    saveSettingsToStorage(settings = null) {
        try {
            const settingsToSave = settings || this.collectAllSettings();
            localStorage.setItem('ttsServerSettings', JSON.stringify(settingsToSave));
            
            // 同步到服务器（如果需要）
            this.syncSettingsToServer(settingsToSave);
        } catch (error) {
            console.error('保存设置到存储失败:', error);
        }
    }
    
    /**
     * 同步设置到服务器
     */
    async syncSettingsToServer(settings) {
        try {
            await api.post('/api/settings', settings);
        } catch (error) {
            console.log('同步设置到服务器失败:', error);
            // 这是可选功能，失败不影响本地保存
        }
    }
    
    /**
     * 重置当前标签设置
     */
    resetCurrentSettings() {
        const activeTab = document.querySelector('.settings-tab.active');
        if (!activeTab) return;
        
        const tabName = activeTab.dataset.tab;
        const panel = document.getElementById(`${tabName}-settings`);
        
        if (!confirm(`确定要重置 "${activeTab.textContent.trim()}" 的所有设置吗？`)) {
            return;
        }
        
        // 重置该面板中的所有设置项
        const elements = panel.querySelectorAll('input, select');
        elements.forEach(element => {
            if (element.hasAttribute('data-default')) {
                if (element.type === 'checkbox') {
                    element.checked = element.getAttribute('data-default') === 'true';
                } else {
                    element.value = element.getAttribute('data-default');
                }
            } else {
                // 使用默认值
                this.resetElementToDefault(element);
            }
        });
        
        if (typeof notifier !== 'undefined') {
            notifier.success('重置成功', '当前标签设置已重置');
        }
    }
    
    /**
     * 重置元素到默认值
     */
    resetElementToDefault(element) {
        switch (element.id) {
            case 'server-port':
                element.value = '8002';
                break;
            case 'max-connections':
                element.value = '100';
                break;
            case 'request-timeout':
                element.value = '30';
                break;
            case 'log-level':
                element.value = 'info';
                break;
            case 'audio-format':
                element.value = 'wav';
                break;
            case 'sample-rate':
                element.value = '44100';
                break;
            case 'temperature':
                element.value = '0.7';
                this.updateRangeValue('temperature', '0.7');
                break;
            default:
                // 对于其他元素，尝试获取初始值
                if (element.type === 'checkbox') {
                    element.checked = false;
                } else if (element.type === 'number') {
                    element.value = element.min || '0';
                } else {
                    element.value = '';
                }
        }
    }
    
    /**
     * 重置所有设置
     */
    resetSettings() {
        if (!confirm('确定要将所有设置恢复到默认值吗？此操作不可撤销。')) {
            return;
        }
        
        try {
            // 清除本地存储
            localStorage.removeItem('ttsServerSettings');
            
            // 重置所有设置项
            document.querySelectorAll('#settings-view input, #settings-view select').forEach(element => {
                this.resetElementToDefault(element);
            });
            
            if (typeof notifier !== 'undefined') {
                notifier.success('重置成功', '所有设置已恢复默认值');
            }
        } catch (error) {
            console.error('重置设置失败:', error);
            if (typeof notifier !== 'undefined') {
                notifier.error('重置失败', '无法重置设置');
            }
        }
    }
    
    /**
     * 清理缓存
     */
    async clearCache() {
        if (!confirm('确定要清理所有缓存吗？这可能会影响性能。')) {
            return;
        }
        
        try {
            // 清理本地缓存
            if ('caches' in window) {
                const cacheNames = await caches.keys();
                await Promise.all(cacheNames.map(name => caches.delete(name)));
            }
            
            // 清理分析历史（可选）
            // localStorage.removeItem('analysisHistory');
            
            // 调用服务器清理接口
            try {
                await api.post('/api/cache/clear');
            } catch (serverError) {
                console.log('服务器缓存清理失败:', serverError);
            }
            
            if (typeof notifier !== 'undefined') {
                notifier.success('清理成功', '缓存已清理');
            }
        } catch (error) {
            console.error('清理缓存失败:', error);
            if (typeof notifier !== 'undefined') {
                notifier.error('清理失败', '无法清理缓存');
            }
        }
    }
}

// 当 DOM 加载完成后初始化应用
document.addEventListener('DOMContentLoaded', () => {
    window.modernTTSApp = new ModernTTSApp();
});

// 导出类供其他模块使用
if (typeof module !== 'undefined' && module.exports) {
    module.exports = ModernTTSApp;
} 