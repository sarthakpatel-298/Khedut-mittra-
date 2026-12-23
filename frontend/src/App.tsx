import React from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AppProvider } from "./contexts/AppContext";
import { Layout } from "./components/Layout";
import { LandingPage } from "./pages/LandingPage";
import { AuthPage } from "./pages/AuthPage";
import { DashboardPage } from "./pages/DashboardPage";
import { CropPlannerPage } from "./pages/CropPlannerPage";
import { MarketPricesPage } from "./pages/MarketPricesPage";
import { CropHealthPage } from "./pages/CropHealthPage";
import { EconomicsPage } from "./pages/EconomicsPage";
import { SmartSellingPage } from "./pages/SmartSellingPage";
import { RiskAlertsPage } from "./pages/RiskAlertsPage";
import { ResourcesPage } from "./pages/ResourcesPage";
import { SchemesPage } from "./pages/SchemesPage";
import { ProfilePage } from "./pages/ProfilePage";
import { AssistantPage } from "./pages/AssistantPage";
import { TransparencyPage } from "./pages/TransparencyPage";

const Shell: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <Layout>{children}</Layout>
);

export const App: React.FC = () => (
  <AppProvider>
    <BrowserRouter>
      <Routes>
        {/* Standalone Landing & Auth Pages */}
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<AuthPage initialMode="login" />} />
        <Route path="/register" element={<AuthPage initialMode="register" />} />

        {/* Authenticated / Guest App Workspace */}
        <Route path="/dashboard" element={<Shell><DashboardPage /></Shell>} />
        <Route path="/crop-planner" element={<Shell><CropPlannerPage /></Shell>} />
        <Route path="/market-prices" element={<Shell><MarketPricesPage /></Shell>} />
        <Route path="/crop-health" element={<Shell><CropHealthPage /></Shell>} />
        <Route path="/economics" element={<Shell><EconomicsPage /></Shell>} />
        <Route path="/smart-selling" element={<Shell><SmartSellingPage /></Shell>} />
        <Route path="/risk-alerts" element={<Shell><RiskAlertsPage /></Shell>} />
        <Route path="/resources" element={<Shell><ResourcesPage /></Shell>} />
        <Route path="/schemes" element={<Shell><SchemesPage /></Shell>} />
        <Route path="/profile" element={<Shell><ProfilePage /></Shell>} />
        <Route path="/assistant" element={<Shell><AssistantPage /></Shell>} />
        <Route path="/transparency" element={<Shell><TransparencyPage /></Shell>} />
      </Routes>
    </BrowserRouter>
  </AppProvider>
);

export default App;
