/**
 * 通知系统
 * 提供简单的通知显示功能
 */
class NotificationSystem {
  constructor() {
    this.container = null;
    this.init();
    this.notificationQueue = [];
    this.isProcessing = false;
  }

  init() {
    // 创建通知容器
    this.container = document.createElement('div');
    this.container.className = 'notification-container';
    document.body.appendChild(this.container);
  }

  /**
   * 显示通知
   * @param {Object} options - 通知选项
   * @param {string} options.type - 通知类型: 'success', 'error', 'info', 'warning'
   * @param {string} options.title - 通知标题
   * @param {string} options.message - 通知内容
   * @param {number} options.duration - 显示时长(毫秒), 默认3000ms
   */
  show(options) {
    const defaultOptions = {
      type: 'info',
      title: '',
      message: '',
      duration: 3000
    };

    const config = { ...defaultOptions, ...options };
    this.notificationQueue.push(config);
    
    if (!this.isProcessing) {
      this.processQueue();
    }
  }

  /**
   * 处理通知队列
   */
  async processQueue() {
    if (this.notificationQueue.length === 0) {
      this.isProcessing = false;
      return;
    }

    this.isProcessing = true;
    const config = this.notificationQueue.shift();
    await this.createNotification(config);
    this.processQueue();
  }

  /**
   * 创建通知元素
   * @param {Object} config - 通知配置
   */
  async createNotification(config) {
    // 创建通知元素
    const notification = document.createElement('div');
    notification.className = `notification ${config.type}`;

    // 图标
    const iconMap = {
      success: '✓',
      error: '✕',
      info: 'ℹ',
      warning: '⚠'
    };

    // 构建通知内容
    notification.innerHTML = `
      <div class="notification-icon">${iconMap[config.type] || 'ℹ'}</div>
      <div class="notification-content">
        <div class="notification-title">${config.title}</div>
        <div class="notification-message">${config.message}</div>
      </div>
      <button class="notification-close">×</button>
    `;

    // 添加到容器
    this.container.appendChild(notification);
    
    // 添加关闭按钮事件
    const closeButton = notification.querySelector('.notification-close');
    closeButton.addEventListener('click', () => this.removeNotification(notification));

    // 设置自动关闭
    return new Promise(resolve => {
      setTimeout(() => {
        this.removeNotification(notification);
        resolve();
      }, config.duration);
    });
  }

  /**
   * 移除通知
   * @param {HTMLElement} notification - 通知元素
   */
  removeNotification(notification) {
    if (!notification || notification.classList.contains('removing')) return;
    
    notification.classList.add('removing');
    
    // 动画结束后移除元素
    setTimeout(() => {
      if (notification.parentNode) {
        notification.parentNode.removeChild(notification);
      }
    }, 300); // 与CSS中的动画时长相同
  }

  /**
   * 成功通知快捷方法
   */
  success(title, message, duration) {
    this.show({ type: 'success', title, message, duration });
  }

  /**
   * 错误通知快捷方法
   */
  error(title, message, duration) {
    this.show({ type: 'error', title, message, duration });
  }

  /**
   * 信息通知快捷方法
   */
  info(title, message, duration) {
    this.show({ type: 'info', title, message, duration });
  }

  /**
   * 警告通知快捷方法
   */
  warning(title, message, duration) {
    this.show({ type: 'warning', title, message, duration });
  }
}

// 创建全局通知实例
const notifier = new NotificationSystem();

// 导出通知系统
window.notifier = notifier; 