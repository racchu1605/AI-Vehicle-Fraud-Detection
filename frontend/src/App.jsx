import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import Layout from "./components/Layout";
import LoginPage from "./pages/LoginPage";
import DashboardPage from "./pages/DashboardPage";
import VehicleDetectionPage from "./pages/VehicleDetectionPage";
import VehicleVerificationPage from "./pages/VehicleVerificationPage";
import FraudDetectionPage from "./pages/FraudDetectionPage";
import VehicleRecordsPage from "./pages/VehicleRecordsPage";
import TrafficMonitoringPage from "./pages/TrafficMonitoringPage";
import BlockchainExplorerPage from "./pages/BlockchainExplorerPage";
import ReportsPage from "./pages/ReportsPage";
import SettingsPage from "./pages/SettingsPage";

function ProtectedRoute({ children }) {
  const { isAuthenticated, loading } = useAuth();
  if (loading) {
    return (
      <div style={{ minHeight: "100vh", display: "grid", placeItems: "center", background: "#0a1628", color: "#fff" }}>
        Verifying session...
      </div>
    );
  }
  return isAuthenticated ? children : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }
          >
            <Route index element={<DashboardPage />} />
            <Route path="detection" element={<VehicleDetectionPage />} />
            <Route path="verification" element={<VehicleVerificationPage />} />
            <Route path="fraud" element={<FraudDetectionPage />} />
            <Route path="records" element={<VehicleRecordsPage />} />
            <Route path="monitoring" element={<TrafficMonitoringPage />} />
            <Route path="blockchain" element={<BlockchainExplorerPage />} />
            <Route path="reports" element={<ReportsPage />} />
            <Route path="settings" element={<SettingsPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
