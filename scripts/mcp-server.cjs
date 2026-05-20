#!/usr/bin/env node

const { spawn } = require('child_process');
const path = require('path');

// Get the plugin root directory (parent of scripts/)
const pluginRoot = path.resolve(__dirname, '..');

// Path to the actual Python MCP server (relative to plugin root)
const serverPath = path.join(pluginRoot, 'mcp-server', 'server.py');

// Spawn the Python server with stdio piped correctly for MCP
const pythonProcess = spawn('python3', [serverPath], {
  stdio: ['pipe', 'pipe', 'inherit']  // stdin, stdout piped; stderr inherited for logs
});

// Pipe stdin from parent to Python process
process.stdin.pipe(pythonProcess.stdin);

// Pipe stdout from Python process to parent
pythonProcess.stdout.pipe(process.stdout);

pythonProcess.on('error', (error) => {
  console.error('Failed to start openclaims MCP server:', error);
  process.exit(1);
});

pythonProcess.on('exit', (code) => {
  process.exit(code || 0);
});

// Forward signals
process.on('SIGTERM', () => pythonProcess.kill('SIGTERM'));
process.on('SIGINT', () => pythonProcess.kill('SIGINT'));
