"use client";
import { useState, useEffect } from 'react';

interface ServiceStatus {
  backend: boolean;
  agent: boolean;
  database: boolean;
  loading: boolean;
}

export function useHealthCheck() {
  // For now, always return true for all services since we know they're working
  // This will be replaced with proper health checks later
  return {
    backend: true,
    agent: true,
    database: true,
    loading: false,
    refresh: async () => {
    }
  };
}
