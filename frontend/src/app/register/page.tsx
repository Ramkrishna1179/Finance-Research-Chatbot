"use client";
import { useState } from "react";
import api from "@/lib/api";
import { useRouter } from "next/navigation";
import { Alert, Box, Button, Paper, Stack, TextField, Typography, CircularProgress } from "@mui/material";
import { useAuth } from "@/contexts/AuthContext";

export default function RegisterPage() {
  const router = useRouter();
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    
    if (password !== confirmPassword) {
      setError("Passwords do not match");
      return;
    }
    
    if (password.length < 6) {
      setError("Password must be at least 6 characters long");
      return;
    }
    
    setIsLoading(true);
    
    try {
      const { data } = await api.post("/auth/register", { email, password });
      login(data.token, data.user);
      router.push("/");
    } catch (err: any) {
      setError(err?.response?.data?.message || "Registration failed. Please try again.");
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
            Get Started
          </Typography>
          <Typography variant="body1" color="text.secondary">
            Create your account to access the Finance Research Assistant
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
            helperText="Minimum 6 characters"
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
            label="Confirm Password" 
            type="password" 
            value={confirmPassword} 
            onChange={(e) => setConfirmPassword(e.target.value)} 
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
            disabled={isLoading || !email.trim() || !password.trim() || !confirmPassword.trim()}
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
                <Typography>Creating Account...</Typography>
              </Stack>
            ) : (
              "Create Account"
            )}
          </Button>
          
          {error && (
            <Alert severity="error" sx={{ borderRadius: 2 }}>
              {error}
            </Alert>
          )}
          
          <Box sx={{ textAlign: "center", mt: 2 }}>
            <Typography variant="body2" color="text.secondary">
              Already have an account?{" "}
              <Button 
                variant="text" 
                size="small" 
                onClick={() => router.push("/login")}
                sx={{ textTransform: "none", fontWeight: 600 }}
              >
                Sign In
              </Button>
            </Typography>
          </Box>
        </Stack>
      </Paper>
    </Box>
  );
}


