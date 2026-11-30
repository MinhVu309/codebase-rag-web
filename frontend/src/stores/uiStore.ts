import { create } from 'zustand';

interface UiState {
  isMobileSidebarOpen: boolean;
  toggleMobileSidebar: () => void;
  closeMobileSidebar: () => void;
  openMobileSidebar: () => void;

  // Desktop sidebar visibility
  isDesktopSidebarOpen: boolean;
  toggleDesktopSidebar: () => void;
  setDesktopSidebarOpen: (open: boolean) => void;
}

const getInitialDesktopSidebarOpen = (): boolean => {
  if (typeof window === 'undefined') return true;
  const saved = localStorage.getItem('codeinsight_desktop_sidebar_open');
  return saved !== null ? saved === 'true' : true;
};

export const useUiStore = create<UiState>((set) => ({
  isMobileSidebarOpen: false,
  toggleMobileSidebar: () => set((state) => ({ isMobileSidebarOpen: !state.isMobileSidebarOpen })),
  closeMobileSidebar: () => set({ isMobileSidebarOpen: false }),
  openMobileSidebar: () => set({ isMobileSidebarOpen: true }),

  isDesktopSidebarOpen: getInitialDesktopSidebarOpen(),
  toggleDesktopSidebar: () =>
    set((state) => {
      const next = !state.isDesktopSidebarOpen;
      try {
        localStorage.setItem('codeinsight_desktop_sidebar_open', String(next));
      } catch {
        // ignore storage errors
      }
      return { isDesktopSidebarOpen: next };
    }),
  setDesktopSidebarOpen: (open: boolean) => {
    try {
      localStorage.setItem('codeinsight_desktop_sidebar_open', String(open));
    } catch {
      // ignore storage errors
    }
    set({ isDesktopSidebarOpen: open });
  },
}));
