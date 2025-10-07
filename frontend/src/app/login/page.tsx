"use client";
import { useState } from "react";
import api from "@/lib/api";
import { useRouter } from "next/navigation";
import { Alert, Box, Button, Paper, Stack, TextField, Typography, CircularProgress } from "@mui/material";
import { useAuth } from "@/contexts/AuthContext";

export default function LoginPage() {
  const router = useRouter();
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsLoading(true);
    
    try {
      const { data } = await api.post("/auth/login", { email, password });
      login(data.token, data.user);
      router.push("/");
    } catch (err: any) {
      setError(err?.response?.data?.message || "Login failed. Please check your credentials.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <Box sx={{ 
      maxWidth: 420, 
      mx: "auto", 
      py: 6,
      minHeight: "80vh",
      display: "flex",
      alignItems: "center"
    }}>
      <Paper elevation={3} sx={{ p: 4, width: "100%" }}>
        <Box sx={{ textAlign: "center", mb: 3 }}>
          <Typography variant="h4" sx={{ mb: 1, fontWeight: 600, color: "primary.main" }}>
            Welcome Back
          </Typography>
          <Typography variant="body1" color="text.secondary">
            Sign in to access the Finance Research Assistant
          </Typography>
        </Box>
        
        <Stack component="form" onSubmit={submit} spacing={3}>
          <TextField 
            label="Email Address" 
            type="email"
            value={email} 
            onChange={(e) => setEmail(e.target.value)} 
            fullWidth 
            required
            disabled={isLoading}
            variant="outlined"
            InputLabelProps={{
              shrink: true,
            }}
            sx={{ 
              '& .MuiOutlinedInput-root': { 
                borderRadius: 2 
              },
              '& .MuiInputLabel-root': {
                '&.Mui-focused': {
                  color: 'primary.main'
                }
              }
            }}
          />
          <TextField 
            label="Password" 
            type="password" 
            value={password} 
            onChange={(e) => setPassword(e.target.value)} 
            fullWidth 
            required
            disabled={isLoading}
            variant="outlined"
            InputLabelProps={{
              shrink: true,
            }}
            sx={{ 
              '& .MuiOutlinedInput-root': { 
                borderRadius: 2 
              },
              '& .MuiInputLabel-root': {
                '&.Mui-focused': {
                  color: 'primary.main'
                }
              }
            }}
          />
          <Button 
            type="submit" 
            variant="contained" 
            size="large"
            disabled={isLoading || !email.trim() || !password.trim()}
            sx={{ 
              py: 1.5, 
              borderRadius: 2, 
              fontWeight: 600,
              textTransform: "none"
            }}
          >
            {isLoading ? (
              <Stack direction="row" spacing={1} alignItems="center">
                <CircularProgress size={20} color="inherit" />
                <Typography>Signing In...</Typography>
              </Stack>
            ) : (
              "Sign In"
            )}
          </Button>
          
          {error && (
            <Alert severity="error" sx={{ borderRadius: 2 }}>
              {error}
            </Alert>
          )}
          
          <Box sx={{ textAlign: "center", mt: 2 }}>
            <Typography variant="body2" color="text.secondary">
              Don't have an account?{" "}
              <Button 
                variant="text" 
                size="small" 
                onClick={() => router.push("/register")}
                sx={{ textTransform: "none", fontWeight: 600 }}
              >
                Create Account
              </Button>
            </Typography>
          </Box>
        </Stack>
      </Paper>
    </Box>
  );
}


