import { create } from 'zustand';

export interface NotificationItem {
  id: string;
  sender: string;
  text: string;
  time: string;
  gradient: string;
  emoji: string;
  isRag: boolean;
  read: boolean;
  href?: string;
  createdAt: number;
}

export interface NotificationBanner {
  id: string;
  sender: string;
  text: string;
  emoji: string;
}

interface NotificationState {
  notifications: NotificationItem[];
  activeBanner: NotificationBanner | null;
  isBannerRetracting: boolean;
  unreadCount: number;
  addNotification: (
    item: Omit<NotificationItem, 'id' | 'time' | 'read' | 'createdAt'> & { time?: string }
  ) => void;
  removeNotification: (id: string) => void;
  markAsRead: (id: string) => void;
  markAllAsRead: () => void;
  clearActiveBanner: () => void;
}

const STORAGE_KEY = 'codeinsight_lucian_notifs';
const LEGACY_SEED_IDS = new Set(['n-1', 'n-2', 'n-3', 'n-4']);

function loadSavedNotifications(): NotificationItem[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    const cleaned = parsed.filter((n) => n && !LEGACY_SEED_IDS.has(n.id));
    if (cleaned.length !== parsed.length) {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(cleaned));
    }
    return cleaned;
  } catch {
    return [];
  }
}

let bannerTimer: ReturnType<typeof setTimeout> | null = null;
let retractTimer: ReturnType<typeof setTimeout> | null = null;

export const useNotificationStore = create<NotificationState>((set) => {
  const initial = loadSavedNotifications();
  const unread = initial.filter((n) => !n.read).length;

  return {
    notifications: initial,
    activeBanner: null,
    isBannerRetracting: false,
    unreadCount: unread,

    addNotification: (item) => {
      const newNotif: NotificationItem = {
        ...item,
        id: `notif-${Date.now()}-${Math.random().toString(36).substring(2, 6)}`,
        time: item.time || 'Vừa xong',
        read: false,
        createdAt: Date.now(),
      };

      if (bannerTimer) clearTimeout(bannerTimer);
      if (retractTimer) clearTimeout(retractTimer);

      set((state) => {
        const updated = [newNotif, ...state.notifications];
        try {
          localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
        } catch {}

        return {
          notifications: updated,
          unreadCount: updated.filter((n) => !n.read).length,
          activeBanner: {
            id: newNotif.id,
            sender: newNotif.sender,
            text: newNotif.text,
            emoji: newNotif.emoji,
          },
          isBannerRetracting: false,
        };
      });

      // After 3500ms, start smooth retract animation back into bell
      retractTimer = setTimeout(() => {
        set({ isBannerRetracting: true });
        // After 400ms retract animation completes, remove activeBanner
        bannerTimer = setTimeout(() => {
          set({ activeBanner: null, isBannerRetracting: false });
        }, 400);
      }, 3600);
    },

    removeNotification: (id: string) => {
      set((state) => {
        const updated = state.notifications.filter((n) => n.id !== id);
        try {
          localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
        } catch {}

        return {
          notifications: updated,
          unreadCount: updated.filter((n) => !n.read).length,
          activeBanner: state.activeBanner?.id === id ? null : state.activeBanner,
        };
      });
    },

    markAsRead: (id: string) => {
      set((state) => {
        const updated = state.notifications.map((n) =>
          n.id === id ? { ...n, read: true } : n
        );
        try {
          localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
        } catch {}

        return {
          notifications: updated,
          unreadCount: updated.filter((n) => !n.read).length,
        };
      });
    },

    markAllAsRead: () => {
      set((state) => {
        const updated = state.notifications.map((n) => ({ ...n, read: true }));
        try {
          localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
        } catch {}

        return {
          notifications: updated,
          unreadCount: 0,
        };
      });
    },

    clearActiveBanner: () => {
      if (bannerTimer) clearTimeout(bannerTimer);
      if (retractTimer) clearTimeout(retractTimer);
      set({ activeBanner: null, isBannerRetracting: false });
    },
  };
});
