const net = require('net');

class ASRSService {
  constructor() {
    this.host = 'localhost';
    this.port = 8888;
    this.timeout = 5000; // 5 second timeout
  }

  /**
   * Send a command to the AS/RS system
   * @param {string} command - The AS/RS command (e.g., 'A1', 'B2S')
   * @returns {Promise<Object>} Response from AS/RS system
   */
  async sendCommand(command) {
    return new Promise((resolve, reject) => {
      const client = new net.Socket();
      let responseData = '';

      // Set timeout
      client.setTimeout(this.timeout);

      client.connect(this.port, this.host, () => {
        console.log(`📡 Connected to AS/RS system, sending command: ${command}`);
        
        // Send command as JSON
        const request = JSON.stringify({ command });
        client.write(request);
      });

      client.on('data', (data) => {
        responseData += data.toString();
      });

      client.on('close', () => {
        try {
          if (responseData) {
            const response = JSON.parse(responseData);
            console.log(`📨 AS/RS Response:`, response);
            resolve(response);
          } else {
            reject(new Error('No response from AS/RS system'));
          }
        } catch (error) {
          reject(new Error(`Invalid JSON response from AS/RS: ${responseData}`));
        }
      });

      client.on('error', (error) => {
        console.error('AS/RS Connection Error:', error.message);
        reject(new Error(`AS/RS system unavailable: ${error.message}`));
      });

      client.on('timeout', () => {
        console.error('AS/RS Connection Timeout');
        client.destroy();
        reject(new Error('AS/RS system timeout'));
      });
    });
  }

  /**
   * Send storage command to AS/RS
   * @param {string} boxId - Box ID (e.g., 'A1', 'B2')
   * @returns {Promise<Object>} Response from AS/RS system
   */
  async sendStorageCommand(boxId) {
    // Ensure the command has 'S' suffix for storage
    const command = boxId.toUpperCase().endsWith('S') ? boxId.toUpperCase() : `${boxId.toUpperCase()}S`;
    
    console.log(`🏪 Sending storage command for box: ${command}`);
    return this.sendCommand(command);
  }

  /**
   * Send retrieval command to AS/RS
   * @param {string} boxId - Box ID (e.g., 'A1', 'B2')
   * @returns {Promise<Object>} Response from AS/RS system
   */
  async sendRetrievalCommand(boxId) {
    // Ensure the command does NOT have 'S' suffix for retrieval
    const command = boxId.toUpperCase().replace(/S$/, '');
    
    console.log(`📤 Sending retrieval command for box: ${command}`);
    return this.sendCommand(command);
  }

  /**
   * Extract box ID from subcom_place
   * @param {string} subcomPlace - Subcompartment place (e.g., 'A12', 'B34')
   * @returns {string} Box ID (e.g., 'A1', 'B3')
   */
  extractBoxId(subcomPlace) {
    if (!subcomPlace || subcomPlace.length < 2) {
      throw new Error(`Invalid subcompartment place: ${subcomPlace}`);
    }

    // Extract letter and first digit (e.g., 'A12' -> 'A1', 'B34' -> 'B3')
    const match = subcomPlace.match(/^([A-E])(\d)/);
    if (!match) {
      throw new Error(`Invalid subcompartment format: ${subcomPlace}`);
    }

    return `${match[1]}${match[2]}`;
  }

  /**
   * Send multiple commands for multiple locations
   * @param {Array<string>} boxIds - Array of box IDs
   * @param {string} action - 'store' or 'retrieve'
   * @returns {Promise<Array>} Array of responses from AS/RS system
   */
  async sendMultipleCommands(boxIds, action) {
    const results = [];
    
    // Process commands sequentially to avoid overwhelming the AS/RS system
    for (const boxId of boxIds) {
      try {
        let result;
        if (action === 'store') {
          result = await this.sendStorageCommand(boxId);
        } else if (action === 'retrieve') {
          result = await this.sendRetrievalCommand(boxId);
        } else {
          throw new Error(`Invalid action: ${action}`);
        }
        
        results.push({
          boxId,
          success: true,
          result
        });

        // Small delay between commands to prevent overwhelming the system
        await new Promise(resolve => setTimeout(resolve, 100));
        
      } catch (error) {
        console.error(`Error processing ${action} command for ${boxId}:`, error.message);
        results.push({
          boxId,
          success: false,
          error: error.message
        });
      }
    }
    
    return results;
  }

  /**
   * Test connection to AS/RS system
   * @returns {Promise<boolean>} True if connection successful
   */
  async testConnection() {
    try {
      console.log('🔍 Testing AS/RS connection...');
      
      // Send a simple test command (you might want to use a specific test command)
      // For now, we'll just try to connect and close
      const client = new net.Socket();
      
      return new Promise((resolve) => {
        client.setTimeout(2000);
        
        client.connect(this.port, this.host, () => {
          console.log('✓ AS/RS system connection test successful');
          client.destroy();
          resolve(true);
        });

        client.on('error', (error) => {
          console.log('✗ AS/RS system connection test failed:', error.message);
          resolve(false);
        });

        client.on('timeout', () => {
          console.log('✗ AS/RS system connection test timeout');
          client.destroy();
          resolve(false);
        });
      });
      
    } catch (error) {
      console.log('✗ AS/RS system connection test failed:', error.message);
      return false;
    }
  }
}

module.exports = new ASRSService();
