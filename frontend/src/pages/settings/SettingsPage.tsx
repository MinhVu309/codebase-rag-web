import React, { useState, useRef, useEffect } from 'react';
import { useAuthStore } from '@/stores/authStore';
import { useThemeStore, ThemeMode } from '@/stores/themeStore';
import { Header } from '@/components/layout/Header';
import { Button } from '@/components/ui/Button';
import { api } from '@/services/api';
import { formatDate } from '@/lib/utils';
import {
  User,
  Shield,
  Activity,
  LogOut,
  Moon,
  Sun,
  Laptop,
  CheckCircle2,
  RefreshCw,
  Copy,
  Check,
  Sparkles,
  Sliders,
  Paintbrush,
  Server,
  KeyRound,
} from 'lucide-react';
import { toast } from 'sonner';
import { useNavigate } from 'react-router-dom';
import { useConfirm } from '@/components/ui/ConfirmDialog';

type SettingsTab = 'all' | 'theme' | 'account' | 'health' | 'session';

export const SettingsPage: React.FC = () => {
  const { user, logout } = useAuthStore();
  const { theme, isDark, setTheme } = useThemeStore();
  const navigate = useNavigate();
  const { confirm } = useConfirm();

  const [activeTab, setActiveTab] = useState<SettingsTab>('all');
  const [healthStatus, setHealthStatus] = useState<string | null>('healthy');
  const [isCheckingHealth, setIsCheckingHealth] = useState(false);
  const [copiedField, setCopiedField] = useState<string | null>(null);

  // Tab indicator sliding calculation
  const tabListRef = useRef<HTMLDivElement>(null);
  const tabRefs = useRef<Map<string, HTMLButtonElement>>(new Map());
  const [tabIndicatorStyle, setTabIndicatorStyle] = useState<{
    left: number;
    width: number;
    opacity: number;
    isReady: boolean;
  }>({
    left: 0,
    width: 0,
    opacity: 0,
    isReady: false,
  });

  // Theme segmented pill sliding calculation
  const themeSegmentRef = useRef<HTMLDivElement>(null);
  const themeBtnRefs = useRef<Map<string, HTMLButtonElement>>(new Map());
  const [themePillStyle, setThemePillStyle] = useState<{
    left: number;
    width: number;
    opacity: number;
    isReady: boolean;
  }>({
    left: 0,
    width: 0,
    opacity: 0,
    isReady: false,
  });

  // Calculate sliding tab indicator position
  useEffect(() => {
    const updateTabPosition = () => {
      const el = tabRefs.current.get(activeTab);
      if (el) {
        setTabIndicatorStyle({
          left: el.offsetLeft,
          width: el.offsetWidth,
          opacity: 1,
          isReady: true,
        });
      }
    };

    const timer = setTimeout(updateTabPosition, 10);
    const frame = requestAnimationFrame(updateTabPosition);
    window.addEventListener('resize', updateTabPosition);
    return () => {
      clearTimeout(timer);
      cancelAnimationFrame(frame);
      window.removeEventListener('resize', updateTabPosition);
    };
  }, [activeTab]);

  // Calculate sliding theme segmented pill position
  useEffect(() => {
    const updateThemePill = () => {
      const el = themeBtnRefs.current.get(theme);
      if (el) {
        setThemePillStyle({
          left: el.offsetLeft,
          width: el.offsetWidth,
          opacity: 1,
          isReady: true,
        });
      }
    };

    const timer = setTimeout(updateThemePill, 10);
    const frame = requestAnimationFrame(updateThemePill);
    window.addEventListener('resize', updateThemePill);
    return () => {
      clearTimeout(timer);
      cancelAnimationFrame(frame);
      window.removeEventListener('resize', updateThemePill);
    };
  }, [theme]);

  const checkHealth = async () => {
    try {
      setIsCheckingHealth(true);
      const res = await api.get<{ status: string }>('/health');
      setHealthStatus(res.data.status);
      toast.success('Hệ thống hoạt động bình thường (Healthy).');
    } catch {
      setHealthStatus('unreachable');
      toast.error('Không thể kết nối tới liveness probe /health.');
    } finally {
      setIsCheckingHealth(false);
    }
  };

  const handleLogout = async () => {
    const ok = await confirm({
      title: 'Đăng xuất khỏi CodeInsight?',
      description: 'Bạn có chắc chắn muốn đăng xuất khỏi phiên làm việc hiện tại không?',
      confirmText: 'Đăng xuất',
      cancelText: 'Hủy',
      variant: 'warning',
      iconType: 'logout',
    });
    if (ok) {
      await logout();
      navigate('/login');
    }
  };

  const handleSelectTheme = (mode: ThemeMode) => {
    setTheme(mode);
    toast.success(
      mode === 'dark'
        ? 'Đã chuyển sang Giao diện Tối (Dark Mode).'
        : mode === 'light'
        ? 'Đã chuyển sang Giao diện Sáng (Light Mode).'
        : 'Đã thiết lập theo Hệ thống (System Default).'
    );
  };

  const handleCopy = (text: string, field: string) => {
    navigator.clipboard.writeText(text);
    setCopiedField(field);
    toast.success(`Đã sao chép ${field} vào clipboard`);
    setTimeout(() => setCopiedField(null), 2000);
  };

  const tabs = [
    { id: 'all' as SettingsTab, label: 'Tất cả cài đặt', icon: Sliders },
    { id: 'theme' as SettingsTab, label: 'Giao diện (Theme)', icon: Paintbrush },
    { id: 'account' as SettingsTab, label: 'Tài khoản & Hồ sơ', icon: User },
    { id: 'health' as SettingsTab, label: 'Hệ thống & Probe', icon: Server },
    { id: 'session' as SettingsTab, label: 'Bảo mật & Phiên', icon: KeyRound },
  ];

  return (
    <>
      <Header breadcrumbs={[{ label: 'Dashboard', href: '/dashboard' }, { label: 'Settings' }]} />

      <main id="main-content" className="min-h-screen pt-14 bg-background text-foreground flex-1 flex flex-col">
        {/* Top Ambient Glow Line */}
        <div className="w-full h-px bg-gradient-to-r from-transparent via-primary/30 to-transparent" />

        <div className="max-w-5xl w-full mx-auto px-4 sm:px-6 py-6 sm:py-8 flex flex-col gap-6">
          {/* Header Title & Intro Banner */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-border/70">
            <div>
              <div className="flex items-center gap-2.5">
                <h1 className="text-2xl sm:text-3xl font-semibold tracking-tight text-foreground">
                  Cài đặt hệ thống
                </h1>
                <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-accent text-accent-foreground text-xs font-mono font-medium shadow-xs">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
                  <span>v1.4</span>
                </span>
              </div>
              <p className="text-xs text-muted-foreground mt-1.5 leading-relaxed max-w-2xl">
                Cấu hình trải nghiệm hiển thị Sáng / Tối, kiểm tra probe backend thời gian thực và quản lý hồ sơ phiên làm việc.
              </p>
            </div>

            {/* Current Active Mode Badge */}
            <div className="flex items-center gap-2 self-start sm:self-center">
              <span className="px-3 py-1.5 rounded-lg bg-card border border-border shadow-xs text-xs font-medium text-foreground flex items-center gap-2">
                {isDark ? (
                  <>
                    <Moon className="w-3.5 h-3.5 text-primary" />
                    <span>Dark Theme Active</span>
                  </>
                ) : (
                  <>
                    <Sun className="w-3.5 h-3.5 text-amber-500" />
                    <span>Light Theme Active</span>
                  </>
                )}
              </span>
            </div>
          </div>

          {/* Functional Settings Navigation Tabs with Animate UI spring.selection */}
          <div className="relative p-1 rounded-xl bg-card border border-border shadow-xs isolate">
            <div
              ref={tabListRef}
              className="relative flex items-center gap-1 overflow-x-auto no-scrollbar scroll-smooth"
            >
              {/* Sliding Active Tab Pill (spring.selection) */}
              <div
                className="pointer-events-none absolute top-0 bottom-0 rounded-lg bg-accent border border-border/80 shadow-xs z-[1]"
                style={{
                  left: `${tabIndicatorStyle.left}px`,
                  width: `${tabIndicatorStyle.width}px`,
                  opacity: tabIndicatorStyle.opacity,
                  transition: tabIndicatorStyle.isReady
                    ? 'left 0.28s cubic-bezier(0.34, 1.35, 0.64, 1), width 0.2s cubic-bezier(0.4, 0, 0.2, 1), opacity 0.15s ease'
                    : 'none',
                }}
              />

              {tabs.map((tab) => {
                const Icon = tab.icon;
                const isActive = activeTab === tab.id;
                return (
                  <button
                    key={tab.id}
                    type="button"
                    ref={(el) => {
                      if (el) tabRefs.current.set(tab.id, el);
                      else tabRefs.current.delete(tab.id);
                    }}
                    onClick={() => setActiveTab(tab.id)}
                    className={`relative z-[2] flex items-center gap-2 px-3.5 py-2 rounded-lg text-xs font-medium whitespace-nowrap transition-all duration-150 active:scale-[0.97] cursor-pointer focus-visible:ring-1 focus-visible:ring-primary focus-visible:outline-none ${
                      isActive
                        ? 'text-foreground font-semibold'
                        : 'text-muted-foreground hover:text-foreground'
                    }`}
                  >
                    <Icon className={`w-3.5 h-3.5 ${isActive ? 'text-primary' : 'text-muted-foreground'}`} />
                    <span>{tab.label}</span>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Section 1: Appearance & Theme Mode (Active when 'all' or 'theme') */}
          {(activeTab === 'all' || activeTab === 'theme') && (
            <div className="p-5 sm:p-6 rounded-2xl bg-card border border-border shadow-xs flex flex-col gap-5 animate-in fade-in duration-200">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-border/70">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-accent text-primary flex items-center justify-center font-bold border border-border shadow-xs">
                    {isDark ? <Moon className="w-5 h-5" /> : <Sun className="w-5 h-5 text-amber-500" />}
                  </div>
                  <div>
                    <h2 className="text-base font-semibold text-foreground tracking-tight">Giao diện hiển thị (Theme)</h2>
                    <p className="text-xs text-muted-foreground mt-0.5">
                      Chuyển đổi giao diện Sáng / Tối hoặc tự động đồng bộ theo hệ điều hành
                    </p>
                  </div>
                </div>

                {/* Sleek Segmented Control with Animate UI Sliding Indicator */}
                <div
                  ref={themeSegmentRef}
                  className="relative p-1 rounded-xl bg-background border border-border flex items-center gap-1 isolate self-start sm:self-center shadow-xs"
                >
                  {/* Sliding Pill Indicator */}
                  <div
                    className="pointer-events-none absolute top-1 bottom-1 rounded-lg bg-card border border-border/80 shadow-xs z-[1]"
                    style={{
                      left: `${themePillStyle.left}px`,
                      width: `${themePillStyle.width}px`,
                      opacity: themePillStyle.opacity,
                      transition: themePillStyle.isReady
                        ? 'left 0.28s cubic-bezier(0.34, 1.35, 0.64, 1), width 0.2s cubic-bezier(0.4, 0, 0.2, 1), opacity 0.15s ease'
                        : 'none',
                    }}
                  />

                  {(['dark', 'light', 'system'] as ThemeMode[]).map((mode) => {
                    const isSelected = theme === mode;
                    return (
                      <button
                        key={mode}
                        type="button"
                        ref={(el) => {
                          if (el) themeBtnRefs.current.set(mode, el);
                          else themeBtnRefs.current.delete(mode);
                        }}
                        onClick={() => handleSelectTheme(mode)}
                        className={`relative z-[2] px-3 py-1.5 rounded-lg text-xs font-medium flex items-center gap-1.5 transition-all duration-150 active:scale-[0.97] cursor-pointer focus-visible:ring-1 focus-visible:ring-primary focus-visible:outline-none ${
                          isSelected ? 'text-foreground font-semibold' : 'text-muted-foreground hover:text-foreground'
                        }`}
                      >
                        {mode === 'dark' && <Moon className="w-3.5 h-3.5" />}
                        {mode === 'light' && <Sun className="w-3.5 h-3.5" />}
                        {mode === 'system' && <Laptop className="w-3.5 h-3.5" />}
                        <span className="capitalize">{mode}</span>
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* 3 Interactive Theme Mode Selector Cards */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                {/* Dark Theme Option */}
                <div
                  onClick={() => handleSelectTheme('dark')}
                  className={`p-4 rounded-xl cursor-pointer border transition-all duration-150 active:scale-[0.98] flex flex-col justify-between gap-3 h-full min-h-[170px] ${
                    theme === 'dark'
                      ? 'bg-accent/40 border-primary ring-2 ring-primary/30 shadow-md'
                      : 'bg-card/70 border-border hover:border-border/80 hover:bg-accent/20'
                  }`}
                >
                  <div className="flex items-start justify-between">
                    <div className="w-9 h-9 rounded-lg bg-[#0d1117] text-[#58a6ff] flex items-center justify-center border border-[#30363d] shadow-xs">
                      <Moon className="w-4 h-4" />
                    </div>
                    {theme === 'dark' && (
                      <span className="w-5 h-5 rounded-full bg-primary text-primary-foreground flex items-center justify-center shadow-xs">
                        <Check className="w-3.5 h-3.5 stroke-[3]" />
                      </span>
                    )}
                  </div>
                  <div>
                    <div className="text-sm font-semibold text-foreground">Giao diện Tối</div>
                    <div className="text-[11px] text-muted-foreground mt-0.5 leading-relaxed line-clamp-2">
                      Tông màu tối GitHub Primer dịu mắt, tránh chữ trắng gắt và chống mỏi mắt khi làm việc ban đêm.
                    </div>
                  </div>
                  {/* Mini Preview Bar */}
                  <div className="h-6 rounded-md bg-[#0d1117] border border-[#30363d] flex items-center px-2 gap-1.5 shadow-2xs">
                    <div className="w-2 h-2 rounded-full bg-[#3fb950]" />
                    <div className="h-1.5 w-12 rounded bg-[#58a6ff]" />
                    <div className="h-1.5 w-8 rounded bg-[#30363d]" />
                  </div>
                </div>

                {/* Light Theme Option */}
                <div
                  onClick={() => handleSelectTheme('light')}
                  className={`p-4 rounded-xl cursor-pointer border transition-all duration-150 active:scale-[0.98] flex flex-col justify-between gap-3 h-full min-h-[170px] ${
                    theme === 'light'
                      ? 'bg-accent/40 border-primary ring-2 ring-primary/30 shadow-md'
                      : 'bg-card/70 border-border hover:border-border/80 hover:bg-accent/20'
                  }`}
                >
                  <div className="flex items-start justify-between">
                    <div className="w-9 h-9 rounded-lg bg-[#ffffff] text-[#0969da] flex items-center justify-center border border-[#d0d7de] shadow-xs">
                      <Sun className="w-4 h-4 text-[#d29922]" />
                    </div>
                    {theme === 'light' && (
                      <span className="w-5 h-5 rounded-full bg-primary text-primary-foreground flex items-center justify-center shadow-xs">
                        <Check className="w-3.5 h-3.5 stroke-[3]" />
                      </span>
                    )}
                  </div>
                  <div>
                    <div className="text-sm font-semibold text-foreground">Giao diện Sáng</div>
                    <div className="text-[11px] text-muted-foreground mt-0.5 leading-relaxed line-clamp-2">
                      Tông màu sáng chuẩn GitHub, chữ than trầm êm dịu, tương phản chuẩn và không gây chói mắt.
                    </div>
                  </div>
                  {/* Mini Preview Bar */}
                  <div className="h-6 rounded-md bg-[#f6f8fa] border border-[#d0d7de] flex items-center px-2 gap-1.5 shadow-2xs">
                    <div className="w-2 h-2 rounded-full bg-[#1a7f37]" />
                    <div className="h-1.5 w-12 rounded bg-[#0969da]" />
                    <div className="h-1.5 w-8 rounded bg-[#d0d7de]" />
                  </div>
                </div>

                {/* System Default Option */}
                <div
                  onClick={() => handleSelectTheme('system')}
                  className={`p-4 rounded-xl cursor-pointer border transition-all duration-150 active:scale-[0.98] flex flex-col justify-between gap-3 h-full min-h-[170px] ${
                    theme === 'system'
                      ? 'bg-accent/40 border-primary ring-2 ring-primary/30 shadow-md'
                      : 'bg-card/70 border-border hover:border-border/80 hover:bg-accent/20'
                  }`}
                >
                  <div className="flex items-start justify-between">
                    <div className="w-9 h-9 rounded-lg bg-accent text-primary flex items-center justify-center border border-border shadow-xs">
                      <Laptop className="w-4 h-4" />
                    </div>
                    {theme === 'system' && (
                      <span className="w-5 h-5 rounded-full bg-primary text-primary-foreground flex items-center justify-center shadow-xs">
                        <Check className="w-3.5 h-3.5 stroke-[3]" />
                      </span>
                    )}
                  </div>
                  <div>
                    <div className="text-sm font-semibold text-foreground">Theo Hệ thống</div>
                    <div className="text-[11px] text-muted-foreground mt-0.5 leading-relaxed line-clamp-2">
                      Tự động chuyển đổi Sáng / Tối theo cấu hình hệ điều hành Windows/macOS.
                    </div>
                  </div>
                  {/* Mini Preview Bar */}
                  <div className="h-6 rounded-md bg-gradient-to-r from-[#f6f8fa] to-[#0d1117] border border-border flex items-center px-2 justify-between shadow-2xs">
                    <span className="text-[9px] font-mono text-muted-foreground">AUTO</span>
                    <span className="text-[9px] font-mono text-muted-foreground">SYNC</span>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Section 2: User Profile & Account (Active when 'all' or 'account') */}
          {(activeTab === 'all' || activeTab === 'account') && (
            <div className="p-5 sm:p-6 rounded-2xl bg-card border border-border shadow-xs flex flex-col gap-5 animate-in fade-in duration-200">
              <div className="flex items-center gap-3 pb-4 border-b border-border/70">
                <div className="w-10 h-10 rounded-xl bg-accent text-primary flex items-center justify-center font-bold border border-border shadow-xs">
                  <User className="w-5 h-5" />
                </div>
                <div>
                  <h2 className="text-base font-semibold text-foreground tracking-tight">Hồ sơ người dùng</h2>
                  <p className="text-xs text-muted-foreground mt-0.5">
                    Thông tin định danh phiên làm việc và mã hóa HttpOnly Cookie
                  </p>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                {/* Email */}
                <div className="p-3.5 rounded-xl bg-background border border-border shadow-xs flex flex-col justify-between gap-1 group">
                  <div className="flex items-center justify-between">
                    <span className="text-muted-foreground uppercase text-[10px] font-semibold tracking-wider">Email</span>
                    {user?.email && (
                      <button
                        type="button"
                        onClick={() => handleCopy(user.email, 'Email')}
                        className="p-1 rounded text-muted-foreground hover:text-foreground hover:bg-accent transition-colors cursor-pointer"
                        title="Sao chép Email"
                      >
                        {copiedField === 'Email' ? <Check className="w-3.5 h-3.5 text-emerald-500" /> : <Copy className="w-3.5 h-3.5" />}
                      </button>
                    )}
                  </div>
                  <span className="text-sm font-semibold text-foreground truncate mt-0.5">{user?.email || 'N/A'}</span>
                </div>

                {/* User ID */}
                <div className="p-3.5 rounded-xl bg-background border border-border shadow-xs flex flex-col justify-between gap-1 group">
                  <div className="flex items-center justify-between">
                    <span className="text-muted-foreground uppercase text-[10px] font-semibold tracking-wider">User ID</span>
                    {user?.id && (
                      <button
                        type="button"
                        onClick={() => handleCopy(user.id, 'User ID')}
                        className="p-1 rounded text-muted-foreground hover:text-foreground hover:bg-accent transition-colors cursor-pointer"
                        title="Sao chép User ID"
                      >
                        {copiedField === 'User ID' ? <Check className="w-3.5 h-3.5 text-emerald-500" /> : <Copy className="w-3.5 h-3.5" />}
                      </button>
                    )}
                  </div>
                  <span className="text-xs font-mono text-foreground truncate mt-0.5">{user?.id || 'N/A'}</span>
                </div>

                {/* Join Date */}
                <div className="p-3.5 rounded-xl bg-background border border-border shadow-xs flex flex-col justify-between gap-1">
                  <span className="text-muted-foreground uppercase text-[10px] font-semibold tracking-wider">Ngày tham gia</span>
                  <span className="text-xs font-medium text-foreground mt-0.5">
                    {user?.createdAt ? formatDate(user.createdAt) : 'N/A'}
                  </span>
                </div>

                {/* Security Mode */}
                <div className="p-3.5 rounded-xl bg-background border border-border shadow-xs flex flex-col justify-between gap-1">
                  <span className="text-muted-foreground uppercase text-[10px] font-semibold tracking-wider">Bảo mật phiên</span>
                  <span className="text-xs text-emerald-500 flex items-center gap-1.5 font-medium mt-0.5">
                    <Shield className="w-3.5 h-3.5" />
                    <span>JWT HttpOnly + Refresh Token Auto-Rotate</span>
                  </span>
                </div>
              </div>
            </div>
          )}

          {/* Section 3: System Health & Diagnostics (Active when 'all' or 'health') */}
          {(activeTab === 'all' || activeTab === 'health') && (
            <div className="p-5 sm:p-6 rounded-2xl bg-card border border-border shadow-xs flex flex-col gap-5 animate-in fade-in duration-200">
              <div className="flex items-center gap-3 pb-4 border-b border-border/70">
                <div className="w-10 h-10 rounded-xl bg-accent text-emerald-500 flex items-center justify-center font-bold border border-border shadow-xs">
                  <Activity className="w-5 h-5" />
                </div>
                <div>
                  <h2 className="text-base font-semibold text-foreground tracking-tight">Trạng thái hệ thống (Health Check)</h2>
                  <p className="text-xs text-muted-foreground mt-0.5">
                    Kiểm tra kết nối trực tiếp đến Web Backend liveness probe
                  </p>
                </div>
              </div>

              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-4 rounded-xl bg-background border border-border shadow-xs">
                <div className="flex items-center gap-3">
                  <span className="relative flex h-3 w-3 shrink-0">
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-500 opacity-75" />
                    <span className="relative inline-flex rounded-full h-3 w-3 bg-emerald-500" />
                  </span>
                  <div>
                    <p className="text-xs font-semibold text-foreground">Backend Liveness Probe</p>
                    <p className="text-[11px] font-mono text-muted-foreground mt-0.5">
                      Endpoint: /health • Status: <span className="text-emerald-500 font-semibold">{healthStatus}</span>
                    </p>
                  </div>
                </div>

                <Button
                  variant="outline"
                  size="sm"
                  icon={<RefreshCw className={`w-3.5 h-3.5 ${isCheckingHealth ? 'animate-spin' : ''}`} />}
                  onClick={checkHealth}
                  disabled={isCheckingHealth}
                  className="active:scale-[0.97] transition-all self-start sm:self-center"
                >
                  Ping kiểm tra
                </Button>
              </div>
            </div>
          )}

          {/* Section 4: Session & Danger Zone (Active when 'all' or 'session') */}
          {(activeTab === 'all' || activeTab === 'session') && (
            <div className="p-5 sm:p-6 rounded-2xl bg-card border border-destructive/40 shadow-xs flex flex-col gap-5 animate-in fade-in duration-200">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div>
                  <h2 className="text-base font-semibold text-destructive tracking-tight">Đăng xuất phiên làm việc</h2>
                  <p className="text-xs text-muted-foreground mt-1 max-w-xl leading-relaxed">
                    Thu hồi refresh token trên database và xóa sạch cookie xác thực an toàn khỏi trình duyệt của bạn.
                  </p>
                </div>
                <Button
                  variant="danger"
                  size="sm"
                  icon={<LogOut className="w-4 h-4" />}
                  onClick={handleLogout}
                  className="active:scale-[0.97] transition-all self-start sm:self-center shrink-0"
                >
                  Đăng xuất
                </Button>
              </div>
            </div>
          )}
        </div>
      </main>
    </>
  );
};
