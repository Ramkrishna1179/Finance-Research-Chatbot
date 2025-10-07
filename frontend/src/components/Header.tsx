"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AppBar, Toolbar, Typography, Button, Stack, Chip, Avatar, Box } from "@mui/material";
import { useAuth } from "@/contexts/AuthContext";

export default function Header() {
  const router = useRouter();
  const { user, token, logout, isLoading } = useAuth();

  const handleLogout = () => {
    logout();
    router.push("/login");
  };

  if (isLoading) {
    return (
      <AppBar position="static" color="transparent" elevation={0} sx={{ borderBottom: "1px solid #eee" }}>
        <Toolbar sx={{ display: "flex", justifyContent: "space-between" }}>
          <Typography variant="h6" component="div">
            Finance Research Chatbot
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Loading...
          </Typography>
        </Toolbar>
      </AppBar>
    );
  }

  return (
    <AppBar position="static" color="transparent" elevation={0} sx={{ borderBottom: "1px solid #eee" }}>
      <Toolbar sx={{ display: "flex", justifyContent: "space-between" }}>
        <Typography variant="h6" component="div" sx={{ fontWeight: 600, color: "primary.main" }}>
          Finance Research Chatbot
        </Typography>
        <Stack direction="row" spacing={2} alignItems="center">
          <Button component={Link} href="/" variant="text" sx={{ fontWeight: 500 }}>
            Home
          </Button>
          {!token ? (
            <>
              <Button component={Link} href="/login" variant="outlined" sx={{ fontWeight: 500 }}>
                Login
              </Button>
              <Button component={Link} href="/register" variant="contained" sx={{ fontWeight: 500 }}>
                Register
              </Button>
            </>
          ) : (
            <Stack direction="row" spacing={2} alignItems="center">
              <Chip
                avatar={<Avatar sx={{ width: 24, height: 24, fontSize: "0.75rem" }}>{user?.email?.[0]?.toUpperCase()}</Avatar>}
                label={user?.email}
                variant="outlined"
                size="small"
                sx={{ fontWeight: 500 }}
              />
              <Button 
                onClick={handleLogout} 
                variant="outlined" 
                color="error" 
                size="small"
                sx={{ fontWeight: 500 }}
              >
                Logout
              </Button>
            </Stack>
          )}
        </Stack>
      </Toolbar>
    </AppBar>
  );
}


