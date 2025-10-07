"use client";
import { useMemo, useRef, useState, useEffect } from "react";
import { 
  Box, Button, Grid, List, ListItem, TextField, Typography, Alert, Card, CardContent, 
  Chip, Stack, Snackbar, Divider, Drawer, IconButton, Paper, Avatar, Tooltip,
  useTheme, useMediaQuery
} from "@mui/material";
import { 
  Menu as MenuIcon, 
  Send as SendIcon, 
  Download as DownloadIcon,
  Chat as ChatIcon,
  History as HistoryIcon,
  Person as PersonIcon,
  Logout as LogoutIcon,
  Add as AddIcon,
  Refresh as RefreshIcon,
  LightMode as LightModeIcon,
  DarkMode as DarkModeIcon
} from "@mui/icons-material";
import Threads from "@/components/Threads";
import { useAuth } from "@/contexts/AuthContext";
import { useHealthCheck } from "@/hooks/useHealthCheck";
import { useTheme as useCustomTheme } from "./providers";
import api from "@/lib/api";

export default function Home() {
  const muiTheme = useTheme();
  const isMobile = useMediaQuery(muiTheme.breakpoints.down('md'));
  const { user, token, isLoading, logout } = useAuth();
  const { backend, agent, database, loading: healthLoading, refresh: refreshHealth } = useHealthCheck();
  const { darkMode, toggleTheme } = useCustomTheme();
  const [query, setQuery] = useState("");
  const [thinking, setThinking] = useState<string[]>([]);
  const [answer, setAnswer] = useState("");
  const [sources, setSources] = useState<{ url: string; title: string; snippet?: string }[]>([]);
  const [threadId, setThreadId] = useState<string>("");
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showError, setShowError] = useState(false);
  const [conversationHistory, setConversationHistory] = useState<any[]>([]);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(!isMobile);
  const [messages, setMessages] = useState<any[]>([]);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const apiBase = useMemo(() => process.env.NEXT_PUBLIC_API_BASE || "http://localhost:3001", []);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, answer]);

  useEffect(() => {
    if (conversationHistory.length > 0) {
      setMessages(conversationHistory);
    }
  }, [conversationHistory]);

  const loadConversationHistory = async (threadId: string) => {
    if (!threadId || !token) return;
    
    setLoadingHistory(true);
    try {
      const response = await api.get(`/messages/${threadId}`);
      setConversationHistory(response.data || []);
    } catch (error) {
      setConversationHistory([]);
    } finally {
      setLoadingHistory(false);
    }
  };

  const loadThreadSources = async (threadId: string) => {
    if (!token || !threadId) return;
    
    try {
      const response = await api.get(`/sources/thread/${threadId}`);
      setSources(response.data || []);
    } catch (error) {
      setSources([]);
    }
  };

  const handleThreadSelect = (thread: any) => {
    setThreadId(thread.id);
    setQuery("");
    setThinking([]);
    setAnswer("");
    setMessages([]);
    loadConversationHistory(thread.id);
    loadThreadSources(thread.id);
    if (isMobile) {
      setSidebarOpen(false);
    }
  };

  const addMessage = (role: 'user' | 'assistant', content: string) => {
    const newMessage = {
      id: Date.now().toString(),
      role,
      content,
      createdAt: new Date().toISOString()
    };
    setMessages(prev => [...prev, newMessage]);
  };


  const startStream = async () => {
    if (!token) {
      setError("Please login to use the research assistant.");
      setShowError(true);
      return;
    }

    if (!query.trim()) {
      setError("Please enter a question to get started.");
      setShowError(true);
      return;
    }

    if (!threadId) {
      setError("Please select or create a thread first.");
      setShowError(true);
      return;
    }

    if (!backend) {
      setError("Backend service is not available. Please try again later.");
      setShowError(true);
      return;
    }

    if (!agent) {
      setError("AI Agent service is not available. Please try again later.");
      setShowError(true);
      return;
    }

    setIsStreaming(true);
    setError(null);
    try {
      setThinking([]);
      setAnswer("");
      setSources([]);
      setThinking(["Connecting to research assistant..."]);
      
      addMessage('user', query);
      setQuery("");
      
      const url = `${apiBase}/agent/threads/${encodeURIComponent(threadId)}/stream`;
      
      const res = await fetch(url, {
        method: "POST",
        headers: { 
          "Content-Type": "application/json", 
          Authorization: `Bearer ${token}` 
        },
        body: JSON.stringify({ query }),
      });
      
      if (!res.ok) {
        if (res.status === 401) {
          setError("Authentication required. Please login to continue.");
          setShowError(true);
          setIsStreaming(false);
          return;
        } else if (res.status === 404) {
          setError("Thread not found. Please create a new thread.");
          setShowError(true);
          setIsStreaming(false);
          return;
        } else {
          setError(`Server error: ${res.status}. Please try again.`);
          setShowError(true);
          setIsStreaming(false);
          return;
        }
      }
      
      if (!res.body) {
        setError("No response received from server. Please try again.");
        setShowError(true);
        setIsStreaming(false);
        return;
      }
      
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let hasError = false;
      
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        
        buffer += decoder.decode(value, { stream: true });
        let idx;
        while ((idx = buffer.indexOf("\n\n")) !== -1) {
          const chunk = buffer.slice(0, idx);
          buffer = buffer.slice(idx + 2);
          const lines = chunk.split("\n");
          let event = "message";
          let data = "";
          
          for (const line of lines) {
            if (line.startsWith("event:")) event = line.slice(6).trim();
            else if (line.startsWith("data:")) data += line.slice(5).trim();
          }
          
          if (data) {
            try {
              const payload = JSON.parse(data);
              
              if (event === "thinking") {
                setThinking((p) => [...p, payload.text]);
              } else if (event === "token") {
                setAnswer((p) => p + payload.text);
              } else if (event === "sources") {
                setSources(payload.items || []);
              } else if (event === "error") {
                hasError = true;
                setThinking((p) => [...p, `Error: ${payload.message || 'Unknown error occurred'}`]);
                setAnswer("I encountered an error while processing your request. Please try again with a different question.");
              } else if (event === "done") {
                if (!hasError) {
                  setThinking((p) => [...p, "Analysis complete!"]);
                  if (answer) {
                    addMessage('assistant', answer);
                  }
                  if (threadId) {
                    loadConversationHistory(threadId);
                    loadThreadSources(threadId);
                  }
                }
                setIsStreaming(false);
              }
            } catch (parseError) {
              // Ignore parse errors
            }
          }
        }
      }
    } catch (e) {
      setError("Connection failed. Unable to connect to the research assistant. Please check your internet connection and try again.");
      setShowError(true);
      setIsStreaming(false);
    }
  };

  const exportReport = (format: 'markdown' | 'html' = 'markdown') => {
    if (!threadId) {
      setError("Please select a thread to export.");
      setShowError(true);
      return;
    }

    const timestamp = new Date().toISOString().split('T')[0];
    const filename = `finance-research-report-${timestamp}.${format}`;
    
    if (format === 'markdown') {
      const reportContent = `# Finance Research Report

**Generated:** ${new Date().toLocaleString()}  
**Thread ID:** ${threadId}  
**Query:** ${messages.find(m => m.role === 'user')?.content || 'Financial Research Query'}

---

## Research Analysis

${answer || 'No analysis available'}

---

## Research Process

${thinking.length > 0 ? '### Thinking Steps\n\n' + thinking.map((step, i) => `${i + 1}. ${step}`).join('\n\n') : ''}

## Sources

${sources.map((source, i) => `${i + 1}. **${source.title}**
   - URL: ${source.url}
   - Summary: ${source.snippet || 'No description available'}`).join('\n\n')}

---

*Report generated by Finance Research Assistant*
`;

      const blob = new Blob([reportContent], { type: 'text/markdown;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } else {
      const htmlContent = `<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Finance Research Report</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; max-width: 800px; margin: 0 auto; padding: 20px; color: #333; }
        h1 { color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; }
        h2 { color: #34495e; margin-top: 30px; }
        h3 { color: #7f8c8d; }
        .meta { background: #f8f9fa; padding: 15px; border-radius: 5px; margin: 20px 0; }
        .analysis { background: #fff; padding: 20px; border-left: 4px solid #3498db; margin: 20px 0; }
        .thinking { background: #f1f2f6; padding: 15px; border-radius: 5px; margin: 10px 0; }
        .sources { margin: 20px 0; }
        .source { background: #fff; border: 1px solid #ddd; padding: 15px; margin: 10px 0; border-radius: 5px; }
        .source a { color: #3498db; text-decoration: none; }
        .source a:hover { text-decoration: underline; }
        .footer { margin-top: 40px; padding-top: 20px; border-top: 1px solid #ddd; color: #7f8c8d; text-align: center; }
    </style>
</head>
<body>
    <h1>Finance Research Report</h1>
    
    <div class="meta">
        <strong>Generated:</strong> ${new Date().toLocaleString()}<br>
        <strong>Thread ID:</strong> ${threadId}<br>
        <strong>Query:</strong> ${messages.find(m => m.role === 'user')?.content || 'Financial Research Query'}
    </div>
    
    <h2>Research Analysis</h2>
    <div class="analysis">
        ${answer || 'No analysis available'}
    </div>
    
    ${thinking.length > 0 ? `
    <h2>Research Process</h2>
    <h3>Thinking Steps</h3>
    ${thinking.map((step, i) => `<div class="thinking"><strong>${i + 1}.</strong> ${step}</div>`).join('')}
    ` : ''}
    
    <h2>Sources</h2>
    <div class="sources">
        ${sources.map((source, i) => `
            <div class="source">
                <strong>${i + 1}. <a href="${source.url}" target="_blank">${source.title}</a></strong><br>
                <em>${source.snippet || 'No description available'}</em>
            </div>
        `).join('')}
    </div>
    
    <div class="footer">
        <em>Report generated by Finance Research Assistant</em>
    </div>
</body>
</html>`;

      const blob = new Blob([htmlContent], { type: 'text/html;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    }
  };

  if (isLoading || healthLoading) {
    return (
      <Box sx={{ 
        display: 'flex', 
        justifyContent: 'center', 
        alignItems: 'center', 
        minHeight: '100vh',
        bgcolor: 'background.default'
      }}>
        <Box sx={{ textAlign: 'center' }}>
          <Typography variant="h6" color="text.secondary" sx={{ mb: 2 }}>
            Finance Research Chatbot
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Loading...
          </Typography>
        </Box>
      </Box>
    );
  }

  if (!token) {
    return (
      <Box sx={{ 
        minHeight: '100vh',
        bgcolor: 'background.default',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        p: 2
      }}>
        <Card elevation={3} sx={{ maxWidth: 500, width: '100%' }}>
          <CardContent sx={{ p: 4, textAlign: 'center' }}>
            <Typography variant="h4" sx={{ mb: 2, color: 'primary.main', fontWeight: 600 }}>
              Finance Research Chatbot
            </Typography>
            <Typography variant="h6" sx={{ mb: 1, color: 'text.primary' }}>
              Authentication Required
            </Typography>
            <Typography variant="body1" color="text.secondary" sx={{ mb: 3 }}>
              Please login to access the Finance Research Assistant
            </Typography>
            <Stack direction="row" spacing={2} justifyContent="center">
              <Button 
                variant="contained" 
                size="large"
                href="/login"
                sx={{ px: 4, py: 1.5, borderRadius: 2, textTransform: 'none', fontWeight: 600 }}
              >
                Login
              </Button>
              <Button 
                variant="outlined" 
                size="large"
                href="/register"
                sx={{ px: 4, py: 1.5, borderRadius: 2, textTransform: 'none', fontWeight: 600 }}
              >
                Register
              </Button>
            </Stack>
          </CardContent>
        </Card>
      </Box>
    );
  }

  return (
    <Box sx={{ display: 'flex', height: '100vh', bgcolor: 'background.default' }}>
      {/* Sidebar */}
      <Drawer
        variant={isMobile ? "temporary" : "permanent"}
        open={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        sx={{
          width: 280,
          flexShrink: 0,
          '& .MuiDrawer-paper': {
            width: 280,
            boxSizing: 'border-box',
            bgcolor: 'background.paper',
            borderRight: '1px solid',
            borderColor: 'divider',
          },
        }}
      >
        {/* Sidebar Header */}
        <Box sx={{ 
          p: 2, 
          borderBottom: '1px solid',
          borderColor: 'divider',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between'
        }}>
          <Typography variant="h6" sx={{ fontWeight: 600, color: 'primary.main' }}>
            Finance Research
          </Typography>
          {isMobile && (
            <IconButton onClick={() => setSidebarOpen(false)} size="small">
              <MenuIcon />
            </IconButton>
          )}
        </Box>

        {/* User Info */}
        <Box sx={{ p: 2, borderBottom: '1px solid', borderColor: 'divider' }}>
          <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
            <Avatar sx={{ bgcolor: 'primary.main', mr: 1, width: 32, height: 32 }}>
              <PersonIcon fontSize="small" />
            </Avatar>
            <Box sx={{ flex: 1, minWidth: 0 }}>
              <Typography variant="body2" sx={{ 
                fontWeight: 500, 
                overflow: 'hidden',
                textOverflow: 'ellipsis',
                whiteSpace: 'nowrap'
              }}>
                {user?.email}
              </Typography>
            </Box>
          </Box>
          <Stack direction="row" spacing={1}>
            <Button
              variant="outlined"
              size="small"
              onClick={logout}
              startIcon={<LogoutIcon />}
              sx={{ flex: 1, textTransform: 'none' }}
            >
              Logout
            </Button>
          </Stack>
        </Box>

        {/* Threads */}
        <Box sx={{ flex: 1, overflow: 'hidden' }}>
          <Threads onSelect={handleThreadSelect} />
        </Box>
      </Drawer>

      {/* Main Content */}
      <Box sx={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        {/* Top Bar */}
        <Paper elevation={1} sx={{ 
          p: 2, 
          display: 'flex', 
          alignItems: 'center', 
          justifyContent: 'space-between',
          bgcolor: 'background.paper',
          borderBottom: '1px solid',
          borderColor: 'divider'
        }}>
          <Box sx={{ display: 'flex', alignItems: 'center' }}>
            {isMobile && (
              <IconButton onClick={() => setSidebarOpen(true)} sx={{ mr: 1 }}>
                <MenuIcon />
              </IconButton>
            )}
            <Typography variant="h6" sx={{ fontWeight: 600, color: 'text.primary' }}>
              Finance Research Assistant
            </Typography>
          </Box>
          
          <Stack direction="row" spacing={1}>
            {(thinking.length > 0 || answer || sources.length > 0) && (
              <>
                <Tooltip title="Export as Markdown">
                  <IconButton 
                    onClick={() => exportReport('markdown')}
                    size="small"
                  >
                    <DownloadIcon />
                  </IconButton>
                </Tooltip>
                <Tooltip title="Export as HTML">
                  <IconButton 
                    onClick={() => exportReport('html')}
                    size="small"
                  >
                    <DownloadIcon />
                  </IconButton>
                </Tooltip>
              </>
            )}
            <Tooltip title={darkMode ? "Switch to Light Mode" : "Switch to Dark Mode"}>
              <IconButton onClick={toggleTheme} size="small">
                {darkMode ? <LightModeIcon /> : <DarkModeIcon />}
              </IconButton>
            </Tooltip>
          </Stack>
        </Paper>

        {/* Chat Area */}
        <Box sx={{ flex: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
          {!threadId ? (
            <Box sx={{ 
              flex: 1, 
              display: 'flex', 
              alignItems: 'center', 
              justifyContent: 'center',
              p: 3
            }}>
              <Box sx={{ textAlign: 'center', maxWidth: 500 }}>
                <ChatIcon sx={{ fontSize: 64, color: 'grey.400', mb: 2 }} />
                <Typography variant="h5" sx={{ mb: 1, color: 'text.primary' }}>
                  Welcome to Finance Research Assistant
                </Typography>
                <Typography variant="body1" color="text.secondary" sx={{ mb: 3 }}>
                  Select or create a thread to start your financial research journey
                </Typography>
                <Button
                  variant="contained"
                  startIcon={<AddIcon />}
                  onClick={() => {
                    // This will be handled by the Threads component
                  }}
                  sx={{ textTransform: 'none' }}
                >
                  Create New Thread
                </Button>
              </Box>
            </Box>
          ) : (
            <>
              {/* Messages */}
              <Box sx={{ 
                flex: 1, 
                overflow: 'auto', 
                p: 2,
                bgcolor: 'background.default'
              }}>
                {messages.length === 0 && !loadingHistory ? (
                  <Box sx={{ 
                    display: 'flex', 
                    alignItems: 'center', 
                    justifyContent: 'center',
                    height: '100%'
                  }}>
                    <Typography variant="body1" color="text.secondary">
                      Start a conversation by asking a finance question below
                    </Typography>
                  </Box>
                ) : (
                  <Stack spacing={2}>
                    {messages.map((message, index) => (
                      <Box key={index} sx={{ 
                        display: 'flex',
                        justifyContent: message.role === 'user' ? 'flex-end' : 'flex-start',
                        alignItems: 'flex-start',
                        gap: 1
                      }}>
                        {message.role === 'assistant' && (
                          <Avatar sx={{ bgcolor: 'primary.main', width: 32, height: 32 }}>
                            <ChatIcon fontSize="small" />
                          </Avatar>
                        )}
                        <Paper
                          elevation={1}
                          sx={{
                            p: 2,
                            maxWidth: '70%',
                            bgcolor: message.role === 'user' ? 'primary.main' : 'background.paper',
                            color: message.role === 'user' ? 'white' : 'text.primary',
                            borderRadius: 2,
                            borderTopLeftRadius: message.role === 'assistant' ? 0.5 : 2,
                            borderTopRightRadius: message.role === 'user' ? 0.5 : 2,
                          }}
                        >
                          <Typography variant="body2" sx={{ 
                            whiteSpace: 'pre-wrap',
                            lineHeight: 1.5
                          }}>
                            {message.content}
                          </Typography>
                          <Typography variant="caption" sx={{ 
                            display: 'block',
                            mt: 1,
                            opacity: 0.7,
                            fontSize: '0.75rem'
                          }}>
                            {new Date(message.createdAt).toLocaleTimeString()}
                          </Typography>
                        </Paper>
                        {message.role === 'user' && (
                          <Avatar sx={{ bgcolor: 'grey.400', width: 32, height: 32 }}>
                            <PersonIcon fontSize="small" />
                          </Avatar>
                        )}
                      </Box>
                    ))}
                    
                    {/* Current streaming message */}
                    {isStreaming && answer && (
                      <Box sx={{ 
                        display: 'flex',
                        justifyContent: 'flex-start',
                        alignItems: 'flex-start',
                        gap: 1
                      }}>
                        <Avatar sx={{ bgcolor: 'primary.main', width: 32, height: 32 }}>
                          <ChatIcon fontSize="small" />
                        </Avatar>
                        <Paper
                          elevation={1}
                          sx={{
                            p: 2,
                            maxWidth: '70%',
                            bgcolor: 'background.paper',
                            borderRadius: 2,
                            borderTopLeftRadius: 0.5,
                          }}
                        >
                          <Typography variant="body2" sx={{ 
                            whiteSpace: 'pre-wrap',
                            lineHeight: 1.5
                          }}>
                            {answer}
                            <Box component="span" sx={{ 
                              display: 'inline-block',
                              width: 8,
                              height: 16,
                              bgcolor: 'primary.main',
                              ml: 0.5,
                              animation: 'blink 1s infinite'
                            }} />
                          </Typography>
                        </Paper>
                      </Box>
                    )}
                    
                    {/* Thinking process */}
                    {thinking.length > 0 && (
                      <Box sx={{ 
                        display: 'flex',
                        justifyContent: 'flex-start',
                        alignItems: 'flex-start',
                        gap: 1
                      }}>
                        <Avatar sx={{ bgcolor: 'secondary.main', width: 32, height: 32 }}>
                          <HistoryIcon fontSize="small" />
                        </Avatar>
                        <Paper
                          elevation={1}
                          sx={{
                            p: 2,
                            maxWidth: '70%',
                            bgcolor: darkMode ? 'grey.800' : 'secondary.50',
                            borderRadius: 2,
                            borderTopLeftRadius: 0.5,
                          }}
                        >
                          <Typography variant="body2" sx={{ 
                            fontWeight: 500,
                            color: 'secondary.main',
                            mb: 1
                          }}>
                            Thinking Process
                          </Typography>
                          {thinking.map((step, i) => (
                            <Typography key={i} variant="body2" sx={{ 
                              mb: 0.5,
                              opacity: 0.8,
                              fontSize: '0.85rem'
                            }}>
                              {step}
                            </Typography>
                          ))}
                        </Paper>
                      </Box>
                    )}
                    
                    <div ref={messagesEndRef} />
                  </Stack>
                )}
              </Box>

              {/* Sources */}
              {sources.length > 0 && (
                <Box sx={{ 
                  p: 2, 
                  bgcolor: 'background.paper',
                  borderTop: '1px solid',
                  borderColor: 'divider',
                  maxHeight: 200,
                  overflow: 'auto'
                }}>
                  <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 600 }}>
                    Research Sources ({sources.length}) {sources.length > 0 && <span style={{ fontSize: '0.75rem', opacity: 0.7 }}>• Saved for reference</span>}
                  </Typography>
                  <Stack spacing={1}>
                    {sources.map((source, i) => (
                      <Box key={i} sx={{ 
                        p: 1, 
                        bgcolor: darkMode ? 'grey.800' : 'grey.50',
                        borderRadius: 1,
                        border: '1px solid',
                        borderColor: 'divider'
                      }}>
                        <Typography variant="body2" sx={{ 
                          fontWeight: 500,
                          color: 'primary.main',
                          mb: 0.5,
                          display: '-webkit-box',
                          WebkitLineClamp: 1,
                          WebkitBoxOrient: 'vertical',
                          overflow: 'hidden'
                        }}>
                          {source.title}
                        </Typography>
                        <Button
                          component="a"
                          href={source.url}
                          target="_blank"
                          rel="noreferrer"
                          size="small"
                          variant="text"
                          sx={{ 
                            textTransform: 'none',
                            fontSize: '0.75rem',
                            p: 0,
                            minWidth: 'auto',
                            color: 'text.secondary'
                          }}
                        >
                          View Source →
                        </Button>
                      </Box>
                    ))}
                  </Stack>
                </Box>
              )}

              {/* Input Area */}
              <Box sx={{ 
                p: 2, 
                bgcolor: 'background.paper',
                borderTop: '1px solid',
                borderColor: 'divider'
              }}>
                <Box sx={{ display: 'flex', gap: 1, alignItems: 'flex-end' }}>
                  <TextField
                    fullWidth
                    placeholder="Ask a finance question..."
                    value={query}
                    onChange={(e) => setQuery(e.target.value)}
                    disabled={isStreaming}
                    variant="outlined"
                    multiline
                    maxRows={4}
                    onKeyPress={(e) => {
                      if (e.key === 'Enter' && !e.shiftKey) {
                        e.preventDefault();
                        startStream();
                      }
                    }}
                    sx={{
                      '& .MuiOutlinedInput-root': {
                        borderRadius: 3,
                        bgcolor: darkMode ? 'grey.800' : 'grey.50',
                        '&:hover': {
                          bgcolor: darkMode ? 'grey.700' : 'grey.100',
                        },
                        '&.Mui-focused': {
                          bgcolor: 'background.paper',
                        }
                      }
                    }}
                  />
                  <Button
                    variant="contained"
                    onClick={startStream}
                    disabled={isStreaming || !query.trim() || !threadId || !backend || !agent}
                    sx={{
                      minWidth: 48,
                      height: 48,
                      borderRadius: '50%',
                      bgcolor: 'primary.main',
                      '&:hover': {
                        bgcolor: 'primary.dark',
                      },
                      '&:disabled': {
                        bgcolor: 'grey.300',
                      }
                    }}
                  >
                    <SendIcon />
                  </Button>
                </Box>
              </Box>
            </>
          )}
        </Box>
      </Box>
      
      <Snackbar
        open={showError}
        autoHideDuration={6000}
        onClose={() => setShowError(false)}
        anchorOrigin={{ vertical: 'top', horizontal: 'center' }}
      >
        <Alert 
          onClose={() => setShowError(false)} 
          severity="error" 
          sx={{ width: '100%' }}
        >
          {error}
        </Alert>
      </Snackbar>
    </Box>
  );
}
