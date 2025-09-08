/**
 * 上下文查看器组件
 * 提供TTS上下文的可视化和管理功能
 */
class ContextViewer {
  constructor(containerId, apiService) {
    this.container = document.getElementById(containerId);
    this.api = apiService || window.api;
    this.maxSegments = 10; // 默认显示的最大段落数
    this.currentContext = null;
    this.init();
  }

  /**
   * 初始化上下文查看器
   */
  init() {
    if (!this.container) {
      console.error('找不到容器元素');
      return;
    }

    // 创建上下文查看器UI
    this.createUI();
    
    // 初始加载上下文数据
    this.loadContextData();
    
    // 设置自动刷新（每30秒）
    this.autoRefreshInterval = setInterval(() => {
      if (this.isVisible()) {
        this.loadContextData();
      }
    }, 30000);
  }

  /**
   * 检查组件是否可见
   */
  isVisible() {
    return this.container.offsetParent !== null;
  }

  /**
   * 创建上下文查看器UI
   */
  createUI() {
    this.container.innerHTML = `
      <div class="context-viewer-header">
        <h3>上下文状态</h3>
        <div class="context-actions">
          <button class="sol-button sol-button-small" id="refresh-context">刷新</button>
          <button class="sol-button sol-button-small sol-button-danger" id="clear-context">清除上下文</button>
        </div>
      </div>
      <div class="context-segments-container">
        <div class="context-segments" id="context-segments">
          <div class="context-loading">
            <div class="context-loading-spinner"></div>
            <p>加载上下文数据...</p>
          </div>
        </div>
      </div>
      <div class="context-controls">
        <div class="context-slider">
          <label for="max-segments">历史片段数: <span id="segments-value">10</span></label>
          <input type="range" id="max-segments" min="5" max="30" step="5" value="10">
        </div>
      </div>
    `;

    // 添加事件监听器
    document.getElementById('refresh-context').addEventListener('click', () => this.loadContextData());
    document.getElementById('clear-context').addEventListener('click', () => this.clearContext());
    
    const segmentsSlider = document.getElementById('max-segments');
    const segmentsValue = document.getElementById('segments-value');
    
    segmentsSlider.addEventListener('input', (e) => {
      this.maxSegments = parseInt(e.target.value);
      segmentsValue.textContent = this.maxSegments;
    });
    
    segmentsSlider.addEventListener('change', () => {
      this.loadContextData();
    });
  }

  /**
   * 加载上下文数据
   */
  async loadContextData() {
    try {
      const segmentsContainer = document.getElementById('context-segments');
      segmentsContainer.innerHTML = `
        <div class="context-loading">
          <div class="context-loading-spinner"></div>
          <p>加载上下文数据...</p>
        </div>
      `;

      const contextData = await this.api.getContextInfo(this.maxSegments);
      this.currentContext = contextData;
      this.renderContextData(contextData);
    } catch (error) {
      console.error('加载上下文数据失败:', error);
      const segmentsContainer = document.getElementById('context-segments');
      segmentsContainer.innerHTML = `
        <div class="context-error">
          <p>加载上下文数据失败: ${error.message}</p>
          <button class="sol-button sol-button-small" id="retry-context">重试</button>
        </div>
      `;
      document.getElementById('retry-context').addEventListener('click', () => this.loadContextData());
    }
  }

  /**
   * 渲染上下文数据
   * @param {Object} contextData - 上下文数据
   */
  renderContextData(contextData) {
    const segmentsContainer = document.getElementById('context-segments');
    
    if (!contextData || !contextData.segments || contextData.segments.length === 0) {
      segmentsContainer.innerHTML = `
        <div class="context-empty">
          <p>当前没有上下文数据</p>
        </div>
      `;
      return;
    }

    let html = `
      <div class="context-info">
        <p><strong>会话ID:</strong> ${contextData.session_id || '默认'}</p>
        <p><strong>上下文窗口大小:</strong> ${contextData.window_size}</p>
        <p><strong>当前片段数:</strong> ${contextData.segments.length}</p>
      </div>
      <div class="context-timeline">
    `;

    // 按时间排序，最新的在底部
    const sortedSegments = [...contextData.segments].reverse();
    
    sortedSegments.forEach((segment, index) => {
      const segmentTypeClass = this.getSegmentTypeClass(segment.segment_type);
      const speakerName = segment.speaker || '未知说话者';
      const emotion = segment.emotion || '未知情感';
      const timestamp = segment.timestamp ? new Date(segment.timestamp).toLocaleString() : '未知时间';
      
      html += `
        <div class="context-segment ${segmentTypeClass}">
          <div class="segment-header">
            <div class="segment-type">${this.formatSegmentType(segment.segment_type)}</div>
            <div class="segment-time">${timestamp}</div>
          </div>
          <div class="segment-content">${segment.text}</div>
          <div class="segment-footer">
            ${segment.speaker ? `<div class="segment-speaker">说话者: ${speakerName}</div>` : ''}
            ${segment.emotion ? `<div class="segment-emotion">情感: ${emotion}</div>` : ''}
          </div>
        </div>
      `;
    });

    html += `</div>`;
    segmentsContainer.innerHTML = html;
  }

  /**
   * 获取片段类型对应的CSS类名
   * @param {string} segmentType - 片段类型
   * @returns {string} - CSS类名
   */
  getSegmentTypeClass(segmentType) {
    switch (segmentType) {
      case 'DIALOGUE':
        return 'segment-dialogue';
      case 'NARRATION':
        return 'segment-narration';
      case 'MONOLOGUE':
        return 'segment-monologue';
      case 'ACTION':
        return 'segment-action';
      case 'ENVIRONMENT':
        return 'segment-environment';
      default:
        return 'segment-unknown';
    }
  }

  /**
   * 格式化片段类型名称
   * @param {string} segmentType - 片段类型
   * @returns {string} - 格式化后的名称
   */
  formatSegmentType(segmentType) {
    const typeMap = {
      'DIALOGUE': '对话',
      'NARRATION': '旁白',
      'MONOLOGUE': '独白',
      'ACTION': '动作',
      'ENVIRONMENT': '环境'
    };
    return typeMap[segmentType] || segmentType;
  }

  /**
   * 清除上下文
   */
  async clearContext() {
    if (!confirm('确定要清除当前所有上下文吗？这将重置对话历史记录。')) {
      return;
    }

    try {
      await this.api.clearContext();
      notify.success('上下文已清除');
      this.loadContextData();
    } catch (error) {
      console.error('清除上下文失败:', error);
      notify.error(`清除上下文失败: ${error.message}`);
    }
  }

  /**
   * 销毁组件
   */
  destroy() {
    if (this.autoRefreshInterval) {
      clearInterval(this.autoRefreshInterval);
    }
  }
}

// 导出组件
window.ContextViewer = ContextViewer; 