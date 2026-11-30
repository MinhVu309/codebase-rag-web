import React, { useEffect, useRef, useState } from 'react';
import { NavLink, useNavigate, useParams, useLocation } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  LayoutDashboard,
  FolderKanban,
  GitFork,
  MessageSquareCode,
  Code2,
  Settings,
  ChevronRight,
  CodeXml,
  X,
  Sparkles,
  PanelLeftClose,
} from 'lucide-react';
import { projectService } from '@/services/projectService';
import { cn } from '@/lib/utils';
import { useUiStore } from '@/stores/uiStore';

export const Sidebar: React.FC = () => {
  const { projectId } = useParams<{ projectId?: string }>();
  const navigate = useNavigate();
  const location = useLocation();
  const { isMobileSidebarOpen, closeMobileSidebar, isDesktopSidebarOpen, toggleDesktopSidebar } = useUiStore();

  const navRef = useRef<HTMLElement>(null);
  const itemRefs = useRef<Map<string, HTMLAnchorElement>>(new Map());

  // Fetch active project detail if projectId exists to display live name
  const { data: project } = useQuery({
    queryKey: ['project', projectId],
    queryFn: () => projectService.get(projectId!),
    enabled: !!projectId,
    staleTime: 60000,
  });

  const [indicatorStyle, setIndicatorStyle] = useState<{
    top: number;
    height: number;
    opacity: number;
    isReady: boolean;
  }>({
    top: 0,
    height: 0,
    opacity: 0,
    isReady: false,
  });

  // Close mobile sidebar on route change
  useEffect(() => {
    closeMobileSidebar();
  }, [location.pathname, closeMobileSidebar]);

  // Close mobile sidebar on Escape key
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') closeMobileSidebar();
    };
    if (isMobileSidebarOpen) {
      window.addEventListener('keydown', handleKeyDown);
    }
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isMobileSidebarOpen, closeMobileSidebar]);

  const navItems = [
    { name: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
    { name: 'Projects', path: '/projects', icon: FolderKanban },
    ...(projectId
      ? [
          { name: 'Repositories', path: `/projects/${projectId}`, icon: GitFork },
          { name: 'AI Chat', path: `/projects/${projectId}/chat`, icon: MessageSquareCode, isAi: true },
          { name: 'Code Explorer', path: `/projects/${projectId}/explorer`, icon: Code2 },
        ]
      : []),
    { name: 'Settings', path: '/settings', icon: Settings },
  ];

  // Match active navigation item with priority for deeper nested paths
  const getActiveItem = () => {
    return navItems.slice().reverse().find((item) => {
      if (item.path === '/dashboard') return location.pathname === '/dashboard';
      if (item.path === '/projects') return location.pathname === '/projects';
      return location.pathname === item.path || location.pathname.startsWith(item.path + '/');
    });
  };

  const activeItem = getActiveItem();

  // Update sliding pill indicator position with spring curve
  useEffect(() => {
    const updatePosition = () => {
      if (!activeItem) {
        setIndicatorStyle((prev) => ({ ...prev, opacity: 0 }));
        return;
      }
      const el = itemRefs.current.get(activeItem.path);
      const navEl = navRef.current;
      if (el && navEl) {
        setIndicatorStyle({
          top: el.offsetTop,
          height: el.offsetHeight,
          opacity: 1,
          isReady: true,
        });
      }
    };

    // Run on microtask and requestAnimationFrame to ensure DOM reflow has settled
    const timer = setTimeout(updatePosition, 10);
    const frame = requestAnimationFrame(updatePosition);

    // Watch for dynamic size changes (e.g. font loading, project item mounts)
    let resizeObserver: ResizeObserver | null = null;
    if (navRef.current) {
      resizeObserver = new ResizeObserver(() => {
        updatePosition();
      });
      resizeObserver.observe(navRef.current);
    }

    window.addEventListener('resize', updatePosition);
    return () => {
      clearTimeout(timer);
      cancelAnimationFrame(frame);
      window.removeEventListener('resize', updatePosition);
      if (resizeObserver) resizeObserver.disconnect();
    };
  }, [location.pathname, activeItem?.path, projectId]);

  const sidebarContent = (
    <div className="flex flex-col justify-between h-full select-none">
      <div className="flex flex-col">
        {/* Brand Header with micro-interaction */}
        <div className="h-14 px-4 border-b border-border flex items-center justify-between">
          <div
            onClick={() => {
              navigate('/dashboard');
              closeMobileSidebar();
            }}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') {
                navigate('/dashboard');
                closeMobileSidebar();
              }
            }}
            className="flex items-center gap-2.5 cursor-pointer group active:scale-95 transition-transform duration-150 select-none"
            title="Về trang Dashboard"
          >
            <div className="w-7 h-7 rounded-lg bg-foreground text-background flex items-center justify-center font-bold text-xs shadow-xs group-hover:rotate-6 group-hover:scale-105 group-hover:shadow-md transition-all duration-200">
              <CodeXml className="w-4 h-4" />
            </div>
            <span className="font-semibold text-sm text-foreground tracking-tight group-hover:text-primary transition-colors duration-200">
              CodeInsight
            </span>
          </div>

          <div className="flex items-center gap-1">
            {/* Desktop Toggle Hide Button */}
            <button
              type="button"
              onClick={toggleDesktopSidebar}
              className="hidden md:flex p-1.5 rounded-lg text-muted-foreground hover:text-foreground hover:bg-muted transition-all duration-150 active:scale-90 focus-visible:ring-1 focus-visible:ring-primary focus-visible:outline-none cursor-pointer"
              aria-label="Ẩn thanh bar tác vụ (Ctrl+B)"
              title="Ẩn thanh bar tác vụ (Ctrl+B)"
            >
              <PanelLeftClose className="w-4 h-4" />
            </button>

            {/* Close button on mobile with micro rotation */}
            <button
              type="button"
              onClick={closeMobileSidebar}
              className="p-1.5 rounded-lg text-muted-foreground hover:text-foreground hover:bg-muted md:hidden transition-all duration-150 active:scale-90 focus-visible:ring-1 focus-visible:ring-primary focus-visible:outline-none group cursor-pointer"
              aria-label="Close navigation menu"
            >
              <X className="w-4 h-4 group-hover:rotate-90 transition-transform duration-200" />
            </button>
          </div>
        </div>

        {/* Quick Project Workspace Selector with pulse & slide */}
        {projectId && (
          <div className="p-2 border-b border-border">
            <button
              onClick={() => {
                navigate('/projects');
                closeMobileSidebar();
              }}
              className="w-full flex items-center justify-between px-3 py-2 rounded-lg bg-card hover:bg-accent/60 border border-border/60 hover:border-border transition-all duration-200 text-left group active:scale-[0.97] cursor-pointer shadow-xs focus-visible:ring-1 focus-visible:ring-primary focus-visible:outline-none"
              type="button"
              title="Đổi dự án đang làm việc"
            >
              <div className="flex items-center gap-2.5 min-w-0">
                <span className="w-2 h-2 rounded-full bg-emerald-500 shrink-0 animate-pulse shadow-[0_0_6px_rgba(16,185,129,0.5)]" />
                <div className="flex flex-col truncate">
                  <span className="text-[10px] text-muted-foreground uppercase font-medium tracking-wider leading-none">
                    Active Project
                  </span>
                  <span className="text-xs font-semibold text-foreground truncate mt-1 group-hover:text-primary transition-colors">
                    {project?.name || 'Workspace'}
                  </span>
                </div>
              </div>
              <ChevronRight className="w-4 h-4 text-muted-foreground group-hover:text-foreground group-hover:translate-x-1 transition-all duration-200 shrink-0" />
            </button>
          </div>
        )}

        {/* Navigation Section Label */}
        <div className="px-4 pt-3.5 pb-1 flex items-center justify-between">
          <span className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground/80">
            Platform
          </span>
          <span className="w-1.5 h-1.5 rounded-full bg-border" />
        </div>

        {/* Animated Navigation Items */}
        <nav ref={navRef} className="relative flex flex-col gap-1 p-2 isolate">
          {/* Sliding Active Pill Indicator (Animate UI spring.selection) */}
          <div
            className="pointer-events-none absolute top-0 left-2 right-2 rounded-lg bg-accent/80 border border-border/70 shadow-xs z-[1]"
            style={{
              transform: `translateY(${indicatorStyle.top}px)`,
              height: `${indicatorStyle.height}px`,
              opacity: indicatorStyle.opacity,
              transition: indicatorStyle.isReady
                ? 'transform 0.28s cubic-bezier(0.34, 1.35, 0.64, 1), height 0.2s cubic-bezier(0.4, 0, 0.2, 1), opacity 0.15s ease'
                : 'none',
            }}
          >
            {/* Left Edge Accent Indicator */}
            <span className="absolute left-0 top-1/2 -translate-y-1/2 w-[3px] h-4 rounded-r-full bg-primary shadow-[0_0_8px_rgba(99,102,241,0.5)]" />
          </div>

          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeItem?.path === item.path;

            return (
              <NavLink
                key={item.path}
                to={item.path}
                ref={(el) => {
                  if (el) itemRefs.current.set(item.path, el);
                  else itemRefs.current.delete(item.path);
                }}
                onClick={closeMobileSidebar}
                className={cn(
                  'group relative z-[2] flex items-center justify-between px-3 py-2 rounded-lg text-xs font-medium cursor-pointer select-none',
                  'transition-all duration-150 ease-out active:scale-[0.97] focus-visible:ring-1 focus-visible:ring-primary focus-visible:outline-none',
                  isActive
                    ? 'text-foreground font-semibold'
                    : 'text-muted-foreground hover:text-foreground hover:bg-muted/40'
                )}
              >
                <div className="flex items-center gap-2.5 min-w-0">
                  <Icon
                    className={cn(
                      'w-4 h-4 shrink-0 transition-all duration-200 ease-out',
                      isActive
                        ? 'text-primary scale-110 drop-shadow-xs'
                        : 'text-muted-foreground group-hover:text-foreground group-hover:scale-110 group-hover:-rotate-3'
                    )}
                  />
                  <span className="truncate transition-transform duration-200 group-hover:translate-x-0.5">
                    {item.name}
                  </span>
                </div>

                {/* Micro Badge for AI Chat */}
                {'isAi' in item && item.isAi && (
                  <span
                    className={cn(
                      'inline-flex items-center gap-1 text-[9.5px] px-1.5 py-0.5 rounded font-mono font-semibold transition-all duration-200',
                      isActive
                        ? 'bg-primary/20 text-primary shadow-xs'
                        : 'opacity-0 group-hover:opacity-100 bg-muted text-muted-foreground'
                    )}
                  >
                    <Sparkles className="w-2.5 h-2.5" />
                    <span>RAG</span>
                  </span>
                )}
              </NavLink>
            );
          })}
        </nav>
      </div>

      {/* Interactive System Status Footer */}
      <div className="p-2 border-t border-border">
        <button
          type="button"
          onClick={() => {
            navigate('/settings');
            closeMobileSidebar();
          }}
          className="w-full flex items-center justify-between px-2.5 py-2 rounded-lg hover:bg-accent/60 transition-all duration-200 text-left group active:scale-[0.97] cursor-pointer"
          title="Cài đặt hệ thống & Trạng thái"
        >
          <div className="flex items-center gap-2">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 inline-block animate-pulse shadow-[0_0_6px_rgba(16,185,129,0.5)]" />
            <span className="text-[11px] font-medium text-muted-foreground group-hover:text-foreground transition-colors">
              Operational
            </span>
          </div>
          <span className="font-mono text-[10px] text-muted-foreground/80 group-hover:text-foreground transition-colors">
            v1.4
          </span>
        </button>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop Persistent Sidebar */}
      <aside
        className={cn(
          'fixed left-0 top-0 h-screen w-64 bg-card border-r border-border z-40 hidden md:flex flex-col',
          'transition-transform duration-300 ease-[cubic-bezier(0.16,1,0.3,1)]',
          isDesktopSidebarOpen ? 'translate-x-0' : '-translate-x-full'
        )}
      >
        {sidebarContent}
      </aside>

      {/* Mobile Backdrop & Drawer */}
      {isMobileSidebarOpen && (
        <div
          className="fixed inset-0 z-50 bg-black/75 md:hidden animate-in fade-in duration-150"
          onClick={closeMobileSidebar}
          aria-hidden="true"
        >
          <div
            className="fixed inset-y-0 left-0 w-64 bg-card border-r border-border shadow-2xl z-50 flex flex-col animate-in slide-in-from-left duration-200"
            onClick={(e) => e.stopPropagation()}
          >
            {sidebarContent}
          </div>
        </div>
      )}
    </>
  );
};
