"use client";
import { useEffect, useState } from "react";
import { 
  Box, Button, Divider, List, ListItem, ListItemButton, ListItemText, 
  Stack, TextField, Typography, IconButton, Tooltip, Paper
} from "@mui/material";
import { Add as AddIcon, Chat as ChatIcon } from "@mui/icons-material";
import api from "@/lib/api";

type Thread = { id: string; title: string | null; createdAt: string };

export default function Threads({ onSelect }: { onSelect: (t: Thread) => void }) {
  const [threads, setThreads] = useState<Thread[]>([]);
  const [title, setTitle] = useState("");
  const [selectedThreadId, setSelectedThreadId] = useState<string | null>(null);
  const token = typeof window !== 'undefined' ? localStorage.getItem('jwt') : null;

  const load = async () => {
    try {
      const { data } = await api.get("/threads?take=50");
      setThreads(data);
      // Auto-select the first thread if available
      if (data.length > 0) {
        setSelectedThreadId(data[0].id);
        onSelect(data[0]);
      }
    } catch (e) {
      // Error occurred
    }
  };

  const create = async () => {
    if (!title.trim()) return;
    try {
      const { data } = await api.post("/threads", { title });
      setTitle("");
      setThreads((p) => [data, ...p]);
      setSelectedThreadId(data.id);
      onSelect(data); // Auto-select the newly created thread
    } catch (e) {
      // Error occurred
    }
  };

  useEffect(() => {
    if (token) load();
  }, [token]);

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* Create Thread Section */}
      <Box sx={{ p: 2, borderBottom: '1px solid', borderColor: 'divider' }}>
        <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 600, color: 'text.secondary' }}>
          New Thread
        </Typography>
        {token ? (
          <Stack direction="row" spacing={1}>
            <TextField 
              size="small" 
              fullWidth 
              placeholder="Thread title..." 
              value={title} 
              onChange={(e) => setTitle(e.target.value)}
              onKeyPress={(e) => {
                if (e.key === 'Enter') {
                  create();
                }
              }}
              sx={{
                '& .MuiOutlinedInput-root': {
                  fontSize: '0.875rem',
                }
              }}
            />
            <Tooltip title="Create Thread">
              <IconButton 
                onClick={create}
                disabled={!title.trim()}
                size="small"
                sx={{
                  bgcolor: 'primary.main',
                  color: 'white',
                  '&:hover': {
                    bgcolor: 'primary.dark',
                  },
                  '&:disabled': {
                    bgcolor: 'grey.300',
                    color: 'grey.500',
                  }
                }}
              >
                <AddIcon fontSize="small" sx={{ color: 'inherit' }} />
              </IconButton>
            </Tooltip>
          </Stack>
        ) : (
          <Typography variant="body2" color="text.secondary" sx={{ fontSize: '0.8rem' }}>
            Login to create threads
          </Typography>
        )}
      </Box>

      {/* Threads List */}
      <Box sx={{ flex: 1, overflow: 'auto' }}>
        {token ? (
          <List dense sx={{ p: 1 }}>
            {threads.length === 0 ? (
              <Box sx={{ p: 2, textAlign: 'center' }}>
                <ChatIcon sx={{ fontSize: 32, color: 'grey.400', mb: 1 }} />
                <Typography variant="body2" color="text.secondary" sx={{ fontSize: '0.8rem' }}>
                  No threads yet. Create one to get started!
                </Typography>
              </Box>
            ) : (
              threads.map((t) => (
                <ListItem key={t.id} disablePadding sx={{ mb: 0.5 }}>
                  <ListItemButton 
                    onClick={() => {
                      setSelectedThreadId(t.id);
                      onSelect(t);
                    }}
                    selected={selectedThreadId === t.id}
                    sx={{
                      borderRadius: 1,
                      minHeight: 48,
                      '&.Mui-selected': {
                        backgroundColor: 'primary.main',
                        color: 'white',
                        '&:hover': {
                          backgroundColor: 'primary.dark',
                        },
                        '& .MuiListItemText-primary': {
                          color: 'white',
                        },
                        '& .MuiListItemText-secondary': {
                          color: 'rgba(255, 255, 255, 0.7)',
                        }
                      },
                      '&:hover': {
                        backgroundColor: 'action.hover',
                      }
                    }}
                  >
                    <ListItemText 
                      primary={
                        <Typography variant="body2" sx={{ 
                          fontWeight: selectedThreadId === t.id ? 600 : 500,
                          fontSize: '0.85rem',
                          lineHeight: 1.3,
                          display: '-webkit-box',
                          WebkitLineClamp: 2,
                          WebkitBoxOrient: 'vertical',
                          overflow: 'hidden'
                        }}>
                          {t.title || `Thread ${t.id.slice(-8)}`}
                        </Typography>
                      } 
                      secondary={
                        <Typography variant="caption" sx={{ 
                          fontSize: '0.75rem',
                          opacity: 0.7
                        }}>
                          {new Date(t.createdAt).toLocaleDateString()}
                        </Typography>
                      }
                    />
                  </ListItemButton>
                </ListItem>
              ))
            )}
          </List>
        ) : (
          <Box sx={{ p: 2, textAlign: 'center' }}>
            <Typography variant="body2" color="text.secondary" sx={{ fontSize: '0.8rem' }}>
              Please login to view threads
            </Typography>
          </Box>
        )}
      </Box>
    </Box>
  );
}


