import React, { useEffect } from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import { Sidebar } from './Sidebar';
import { useUiStore } from '@/stores/uiStore';
import { cn } from '@/lib/utils';

export const AppLayout: React.FC = () => {
  const { pathname } = useLocation();
  const { isDesktopSidebarOpen, toggleDesktopSidebar } = useUiStore();

  // Keep chat shell mounted smoothly when switching between conversations
  const pageKey = pathname.replace(/\/chat\/[^/]+$/, '/chat');

  // Global keyboard shortcut Ctrl+B / Cmd+B to toggle desktop sidebar
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'b') {
        // If not in an active editable field or if shortcut pressed intentionally
        const target = e.target as HTMLElement | null;
        const isInputField =
          target && (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.isContentEditable);
        if (!isInputField) {
          e.preventDefault();
          toggleDesktopSidebar();
        }
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [toggleDesktopSidebar]);

  return (
    <div className="min-h-screen bg-background text-foreground flex flex-col md:flex-row">
      {/* Accessibility: Skip to Main Content Link */}
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:px-3 focus:py-1.5 focus:bg-foreground focus:text-background focus:rounded-md focus:shadow-md focus:text-xs focus:font-medium focus:outline-none focus:ring-2 focus:ring-primary"
      >
        Skip to main content
      </a>

      <Sidebar />

      <div
        key={pageKey}
        className={cn(
          'flex flex-col flex-1 min-h-screen min-w-0 animate-page-enter',
          'transition-[padding-left] duration-300 ease-[cubic-bezier(0.16,1,0.3,1)]',
          isDesktopSidebarOpen ? 'pl-0 md:pl-64' : 'pl-0'
        )}
      >
        <Outlet />
      </div>
    </div>
  );
};
