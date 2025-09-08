/**
 * API交互模块
 * 提供与后端API的交互功能
 */
class ApiService {
  constructor() {
    this.baseUrl = window.location.origin;
  }

  /**
   * 发送GET请求
   * @param {string} endpoint - API端点
   * @param {Object} params - 查询参数
   * @returns {Promise<any>} - 响应数据
   */
  async get(endpoint, params = {}) {
    try {
      // 构建URL查询参数
      const url = new URL(`${this.baseUrl}${endpoint}`);
      Object.keys(params).forEach(key => {
        if (params[key] !== undefined && params[key] !== null) {
          url.searchParams.append(key, params[key]);
        }
      });

      // 发送请求
      const response = await fetch(url, {
        method: 'GET',
        headers: {
          'Accept': 'application/json'
        }
      });

      // 检查响应状态
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `请求失败: ${response.status}`);
      }

      // 解析响应
      const contentType = response.headers.get('content-type');
      if (contentType && contentType.includes('application/json')) {
        return await response.json();
      }
      
      return await response.text();
    } catch (error) {
      console.error('API GET请求错误:', error);
      throw error;
    }
  }

  /**
   * 发送POST请求
   * @param {string} endpoint - API端点
   * @param {Object} data - 请求数据
   * @returns {Promise<any>} - 响应数据
   */
  async post(endpoint, data = {}) {
    try {
      // 发送请求
      const response = await fetch(`${this.baseUrl}${endpoint}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json'
        },
        body: JSON.stringify(data)
      });

      // 检查响应状态
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `请求失败: ${response.status}`);
      }

      // 解析响应
      const contentType = response.headers.get('content-type');
      if (contentType && contentType.includes('application/json')) {
        return await response.json();
      }
      
      return await response.text();
    } catch (error) {
      console.error('API POST请求错误:', error);
      throw error;
    }
  }

  /**
   * 获取模型列表
   * @returns {Promise<Array>} - 模型列表
   */
  async getModels() {
    return this.get('/api/models');
  }

  /**
   * 获取参考音频列表
   * @param {string} modelName - 模型名称
   * @returns {Promise<Array>} - 参考音频列表
   */
  async getReferenceAudios(modelName) {
    return this.get('/api/reference_audios', { model_name: modelName });
  }

  /**
   * 获取情感列表
   * @returns {Promise<Array>} - 情感列表
   */
  async getEmotions() {
    return this.get('/api/emotions');
  }

  /**
   * 生成TTS音频
   * @param {Object} params - TTS参数
   * @returns {Promise<Blob>} - 音频数据
   */
  async generateTTS(params) {
    try {
      const response = await fetch(`${this.baseUrl}/api/tts`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(params)
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `TTS生成失败: ${response.status}`);
      }

      return await response.blob();
    } catch (error) {
      console.error('TTS生成错误:', error);
      throw error;
    }
  }

  /**
   * 获取系统设置
   * @returns {Promise<Object>} - 系统设置
   */
  async getSettings() {
    return this.get('/api/settings');
  }

  /**
   * 更新系统设置
   * @param {Object} settings - 系统设置
   * @returns {Promise<Object>} - 更新后的系统设置
   */
  async updateSettings(settings) {
    return this.post('/api/settings', settings);
  }

  /**
   * 分析文本
   * @param {string} text - 待分析文本
   * @returns {Promise<Object>} - 分析结果
   */
  async analyzeText(text) {
    return this.post('/api/analyze', { text });
  }

  /**
   * 获取服务器状态
   * @returns {Promise<Object>} - 服务器状态
   */
  async getStatus() {
    return this.get('/api/status');
  }

  /**
   * TTS全链条dryrun测试（不生成音频，仅返回分析和推理参数）
   * @param {Object} params - TTS参数
   * @returns {Promise<Object>} - dryrun链路分析结果
   */
  async ttsDryrun(params) {
    try {
      const response = await fetch(`${this.baseUrl}/tts-dryrun`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json'
        },
        body: JSON.stringify(params)
      });
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `TTS dryrun失败: ${response.status}`);
      }
      return await response.json();
    } catch (error) {
      console.error('TTS dryrun错误:', error);
      throw error;
    }
  }

  /**
   * 获取当前上下文信息
   * @param {number} maxSegments - 最大历史片段数量
   * @returns {Promise<Object>} - 上下文信息
   */
  async getContextInfo(maxSegments = 10) {
    try {
      const response = await fetch(`${this.baseUrl}/api/context-info?max_segments=${maxSegments}`, {
        method: 'GET',
        headers: {
          'Accept': 'application/json'
        }
      });
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `获取上下文信息失败: ${response.status}`);
      }
      return await response.json();
    } catch (error) {
      console.error('获取上下文信息错误:', error);
      throw error;
    }
  }

  /**
   * 清除当前上下文
   * @returns {Promise<Object>} - 操作结果
   */
  async clearContext() {
    try {
      const response = await fetch(`${this.baseUrl}/api/clear-context`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json'
        },
        body: JSON.stringify({ confirm: true })
      });
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `清除上下文失败: ${response.status}`);
      }
      return await response.json();
    } catch (error) {
      console.error('清除上下文错误:', error);
      throw error;
    }
  }

  /**
   * 获取文本分析配置
   * @returns {Promise<Object>} - 文本分析配置
   */
  async getTextParsingConfig() {
    return this.get('/api/text-parsing-config');
  }

  /**
   * 更新文本分析配置
   * @param {Object} config - 文本分析配置
   * @returns {Promise<Object>} - 更新后的配置
   */
  async updateTextParsingConfig(config) {
    return this.post('/api/text-parsing-config', config);
  }

  /**
   * 获取LLM配置
   * @returns {Promise<Object>} - LLM配置
   */
  async getLLMConfig() {
    return this.get('/api/llm-config');
  }

  /**
   * 更新LLM配置
   * @param {Object} config - LLM配置
   * @returns {Promise<Object>} - 更新后的配置
   */
  async updateLLMConfig(config) {
    return this.post('/api/llm-config', config);
  }

  /**
   * 获取TTS推理配置
   * @returns {Promise<Object>} - TTS推理配置
   */
  async getTTSInferConfig() {
    return this.get('/api/tts-infer-config');
  }

  /**
   * 更新TTS推理配置
   * @param {Object} config - TTS推理配置
   * @returns {Promise<Object>} - 更新后的配置
   */
  async updateTTSInferConfig(config) {
    return this.post('/api/tts-infer-config', config);
  }

  /**
   * 获取音色映射配置
   * @returns {Promise<Object>} - 音色映射配置
   */
  async getVoiceMapConfig() {
    return this.get('/api/voice-map');
  }

  /**
   * 更新音色映射配置
   * @param {Object} config - 音色映射配置
   * @returns {Promise<Object>} - 更新后的配置
   */
  async updateVoiceMapConfig(config) {
    return this.post('/api/voice-map', config);
  }

  /**
   * 获取会话列表
   * @returns {Promise<Array>} - 会话列表
   */
  async getSessions() {
    return this.get('/api/sessions');
  }

  /**
   * 创建新会话
   * @param {string} sessionName - 会话名称
   * @returns {Promise<Object>} - 创建结果
   */
  async createSession(sessionName) {
    return this.post('/api/sessions', { name: sessionName });
  }

  /**
   * 删除会话
   * @param {string} sessionId - 会话ID
   * @returns {Promise<Object>} - 删除结果
   */
  async deleteSession(sessionId) {
    return this.post('/api/sessions/delete', { session_id: sessionId });
  }

  /**
   * 切换会话
   * @param {string} sessionId - 会话ID
   * @returns {Promise<Object>} - 切换结果
   */
  async switchSession(sessionId) {
    return this.post('/api/sessions/switch', { session_id: sessionId });
  }

  /**
   * 使用指定会话生成TTS音频
   * @param {Object} params - TTS参数
   * @returns {Promise<Blob>} - 音频数据
   */
  async generateTTSWithSession(params) {
    try {
      const response = await fetch(`${this.baseUrl}/api/tts-session`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(params)
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || `TTS生成失败: ${response.status}`);
      }

      return await response.blob();
    } catch (error) {
      console.error('TTS生成错误:', error);
      throw error;
    }
  }
}

// 创建全局API实例
const api = new ApiService();

// 导出API服务
window.api = api; 