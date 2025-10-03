const EventEmitter = require('events');
const OrderModel = require('../models/order');

/**
 * AS/RS Order Monitor
 * Monitors new orders and automatically triggers AS/RS operations
 */
class ASRSOrderMonitor extends EventEmitter {
  constructor() {
    super();
    this.isMonitoring = false;
    this.lastOrderId = 0;
    this.checkInterval = 5000; // Check every 5 seconds
    this.intervalId = null;
  }

  /**
   * Start monitoring for new orders
   */
  async startMonitoring() {
    if (this.isMonitoring) {
      console.log('📊 AS/RS Order Monitor is already running');
      return;
    }

    console.log('🚀 Starting AS/RS Order Monitor...');
    
    try {
      // Get the latest order ID to start monitoring from
      const recentOrders = await OrderModel.getAllOrders(1);
      this.lastOrderId = recentOrders.length > 0 ? recentOrders[0].order_id : 0;
      
      this.isMonitoring = true;
      this.intervalId = setInterval(() => this.checkForNewOrders(), this.checkInterval);
      
      console.log(`✅ AS/RS Order Monitor started (checking every ${this.checkInterval/1000}s)`);
      console.log(`📍 Monitoring from order ID: ${this.lastOrderId}`);
      
      this.emit('monitorStarted', { lastOrderId: this.lastOrderId });
    } catch (error) {
      console.error('❌ Failed to start AS/RS Order Monitor:', error.message);
      throw error;
    }
  }

  /**
   * Stop monitoring
   */
  stopMonitoring() {
    if (!this.isMonitoring) {
      console.log('📊 AS/RS Order Monitor is not running');
      return;
    }

    console.log('🛑 Stopping AS/RS Order Monitor...');
    
    if (this.intervalId) {
      clearInterval(this.intervalId);
      this.intervalId = null;
    }
    
    this.isMonitoring = false;
    console.log('✅ AS/RS Order Monitor stopped');
    
    this.emit('monitorStopped');
  }

  /**
   * Check for new orders and process them
   */
  async checkForNewOrders() {
    try {
      // Get orders newer than our last processed order
      const newOrders = await this.getOrdersSince(this.lastOrderId);
      
      if (newOrders.length > 0) {
        console.log(`🆕 Found ${newOrders.length} new order(s) to process`);
        
        for (const order of newOrders) {
          await this.processNewOrder(order);
          this.lastOrderId = Math.max(this.lastOrderId, order.order_id);
        }
      }
    } catch (error) {
      console.error('❌ Error checking for new orders:', error.message);
      this.emit('monitorError', error);
    }
  }

  /**
   * Get orders since a specific order ID
   */
  async getOrdersSince(lastOrderId) {
    try {
      const db = require('../config/db');
      const [rows] = await db.query(
        `SELECT o.*, 
                GROUP_CONCAT(
                  CONCAT(oi.quantity, 'x ', i.name, ' (ID:', oi.item_id, ')') 
                  SEPARATOR ', '
                ) as items_summary
         FROM Orders o
         LEFT JOIN OrderItems oi ON o.order_id = oi.order_id
         LEFT JOIN Items i ON oi.item_id = i.item_id
         WHERE o.order_id > ?
         GROUP BY o.order_id
         ORDER BY o.order_id ASC`,
        [lastOrderId]
      );
      return rows;
    } catch (error) {
      throw new Error(`Error fetching new orders: ${error.message}`);
    }
  }

  /**
   * Process a new order for AS/RS operations
   */
  async processNewOrder(order) {
    console.log(`🔄 Processing new order #${order.order_id} by ${order.customer_name}`);
    console.log(`📦 Items: ${order.items_summary}`);
    
    try {
      // Get detailed order information including items
      const detailedOrder = await OrderModel.getOrderById(order.order_id);
      
      if (!detailedOrder || !detailedOrder.items || detailedOrder.items.length === 0) {
        console.log(`⚠️  Order #${order.order_id} has no items to process`);
        return;
      }

      // Emit order processing event
      this.emit('orderProcessing', {
        orderId: order.order_id,
        customerName: order.customer_name,
        itemCount: detailedOrder.items.length,
        totalAmount: order.total_amount
      });

      // Note: The actual AS/RS commands are already sent in OrderModel.createOrder()
      // This monitor is for logging and additional processing if needed
      
      console.log(`✅ Order #${order.order_id} processed successfully`);
      
      this.emit('orderProcessed', {
        orderId: order.order_id,
        customerName: order.customer_name,
        success: true
      });

    } catch (error) {
      console.error(`❌ Error processing order #${order.order_id}:`, error.message);
      
      this.emit('orderProcessed', {
        orderId: order.order_id,
        customerName: order.customer_name,
        success: false,
        error: error.message
      });
    }
  }

  /**
   * Get monitoring status
   */
  getStatus() {
    return {
      isMonitoring: this.isMonitoring,
      lastOrderId: this.lastOrderId,
      checkInterval: this.checkInterval
    };
  }
}

module.exports = ASRSOrderMonitor;
