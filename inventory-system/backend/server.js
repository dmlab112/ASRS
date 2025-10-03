const express = require('express');
const cors = require('cors');
const dotenv = require('dotenv');

// Load environment variables
dotenv.config();

// Import routes
const boxRoutes = require('./routes/boxRoutes');
const itemRoutes = require('./routes/itemRoutes');
const subCompartmentRoutes = require('./routes/subCompartmentRoutes');
const transactionRoutes = require('./routes/transactionRoutes');
const orderRoutes = require('./routes/orderRoutes');

// Import AS/RS Order Monitor
const ASRSOrderMonitor = require('./services/orderMonitor');

// Initialize app
const app = express();

// Middleware
app.use(cors());
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// Mount routes
app.use('/api/boxes', boxRoutes);
app.use('/api/items', itemRoutes);
app.use('/api/subcompartments', subCompartmentRoutes);
app.use('/api/transactions', transactionRoutes);
app.use('/api/orders', orderRoutes);

// Root route
app.get('/', (req, res) => {
  res.send('Inventory Management System API');
});

// Error handling middleware
app.use((err, req, res, next) => {
  console.error(err.stack);
  res.status(500).json({
    success: false,
    error: 'Server Error',
    message: process.env.NODE_ENV === 'development' ? err.message : 'Something went wrong'
  });
});

// Set port
const PORT = process.env.PORT || 5001;

// Start server
app.listen(PORT, async () => {
  console.log(`🚀 Server running in ${process.env.NODE_ENV} mode on port ${PORT}`);
  console.log(`🌐 API Available at: http://localhost:${PORT}`);
  
  // Initialize AS/RS Order Monitor
  try {
    const orderMonitor = new ASRSOrderMonitor();
    
    // Set up event listeners
    orderMonitor.on('monitorStarted', (data) => {
      console.log(`🎯 AS/RS Order Monitor started - tracking from order ID: ${data.lastOrderId}`);
    });
    
    orderMonitor.on('orderProcessing', (data) => {
      console.log(`🔄 Processing order #${data.orderId} for ${data.customerName} (${data.itemCount} items, $${data.totalAmount})`);
    });
    
    orderMonitor.on('orderProcessed', (data) => {
      if (data.success) {
        console.log(`✅ Order #${data.orderId} processed successfully - AS/RS commands sent`);
      } else {
        console.log(`❌ Order #${data.orderId} processing failed: ${data.error}`);
      }
    });
    
    orderMonitor.on('monitorError', (error) => {
      console.error(`🚨 AS/RS Monitor Error: ${error.message}`);
    });
    
    // Start monitoring
    await orderMonitor.startMonitoring();
    
    // Make monitor globally available
    global.asrsOrderMonitor = orderMonitor;
    
  } catch (error) {
    console.error('❌ Failed to start AS/RS Order Monitor:', error.message);
    console.log('⚠️  Server will continue without order monitoring');
  }
});
