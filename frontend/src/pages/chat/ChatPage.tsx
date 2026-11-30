import React, { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { projectService } from '@/services/projectService';
import { chatService } from '@/services/chatService';
import { useAuthStore } from '@/stores/authStore';
import { MessageItem } from '@/components/chat/MessageItem';
import { CitationDrawer } from '@/components/chat/CitationDrawer';
import { Header } from '@/components/layout/Header';
import { getErrorMessage, cn } from '@/lib/utils';
import type { CitationDto } from '@/types/api';
import {
  Send,
  Plus,
  MessageSquare,
  Edit2,
  Trash2,
  SlidersHorizontal,
  Code2,
  AlertCircle,
  Loader2,
  Search,
  BookOpen,
  Sparkles,
  PanelLeft,
  GitFork,
  Layers,
  Check,
  ChevronDown,
} from 'lucide-react';
import { toast } from 'sonner';
import { useConfirm } from '@/components/ui/ConfirmDialog';
import { Modal } from '@/components/ui/Modal';
import { useNotificationStore } from '@/stores/notificationStore';
import { repositoryService } from '@/services/repositoryService';
import { IndexingPipelineStepper } from '@/components/repository/IndexingPipelineStepper';
import { AiThinkingIndicator } from '@/components/chat/AiThinkingIndicator';
import { useSlidingIndicator } from '@/hooks/useSlidingIndicator';

export const ChatPage: React.FC = () => {
  const { projectId, conversationId } = useParams<{ projectId: string; conversationId?: string }>();
  const { confirm } = useConfirm();
  const { addNotification } = useNotificationStore();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { user } = useAuthStore();

  const [question, setQuestion] = useState('');
  const [isSending, setIsSending] = useState(false);
  const [topK, setTopK] = useState(8);
  const [selectedCitation, setSelectedCitation] = useState<CitationDto | null>(null);
  const [isDrawerOpen, setIsDrawerOpen] = useState(false);
  const [isRenameOpen, setIsRenameOpen] = useState(false);
  const [renameTargetId, setRenameTargetId] = useState<string | null>(null);
  const [newTitle, setNewTitle] = useState('');
  const [searchConvQuery, setSearchConvQuery] = useState('');
  const [isTopKOpen, setIsTopKOpen] = useState(false);
  const [isRepoPopoverOpen, setIsRepoPopoverOpen] = useState(false);
  const [isMobileHistoryOpen, setIsMobileHistoryOpen] = useState(false);

  // Resizable Conversation List Panel (Desktop)
  const [convSidebarWidth, setConvSidebarWidth] = useState<number>(() => {
    if (typeof window === 'undefined') return 256;
    const saved = localStorage.getItem('codeinsight_chat_conv_sidebar_width');
    const parsed = saved ? parseInt(saved, 10) : 256;
    return Number.isFinite(parsed) && parsed >= 180 && parsed <= 500 ? parsed : 256;
  });
  const [isResizingConv, setIsResizingConv] = useState(false);
  const [isConvSidebarCollapsed, setIsConvSidebarCollapsed] = useState(false);

  const handleStartResize = (e: React.MouseEvent) => {
    e.preventDefault();
    setIsResizingConv(true);

    const startX = e.clientX;
    const startWidth = convSidebarWidth;

    const handleMouseMove = (moveEvent: MouseEvent) => {
      const delta = moveEvent.clientX - startX;
      const nextWidth = Math.min(Math.max(startWidth + delta, 180), 500);
      setConvSidebarWidth(nextWidth);
    };

    const handleMouseUp = (upEvent: MouseEvent) => {
      const delta = upEvent.clientX - startX;
      const finalWidth = Math.min(Math.max(startWidth + delta, 180), 500);
      setConvSidebarWidth(finalWidth);
      try {
        localStorage.setItem('codeinsight_chat_conv_sidebar_width', String(finalWidth));
      } catch {
        // ignore
      }
      setIsResizingConv(false);
      window.removeEventListener('mousemove', handleMouseMove);
      window.removeEventListener('mouseup', handleMouseUp);
    };

    window.addEventListener('mousemove', handleMouseMove);
    window.addEventListener('mouseup', handleMouseUp);
  };

  const handleResetSidebarWidth = () => {
    setConvSidebarWidth(256);
    try {
      localStorage.setItem('codeinsight_chat_conv_sidebar_width', '256');
    } catch {
      // ignore
    }
    toast.info('Đã đặt lại độ rộng danh sách hội thoại về mặc định (256px).');
  };

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const topKRef = useRef<HTMLDivElement>(null);
  const repoPopoverRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!isTopKOpen && !isRepoPopoverOpen) return;
    const handleOutside = (e: MouseEvent) => {
      if (isTopKOpen && topKRef.current && !topKRef.current.contains(e.target as Node)) {
        setIsTopKOpen(false);
      }
      if (isRepoPopoverOpen && repoPopoverRef.current && !repoPopoverRef.current.contains(e.target as Node)) {
        setIsRepoPopoverOpen(false);
      }
    };
    const handleEsc = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setIsTopKOpen(false);
        setIsRepoPopoverOpen(false);
      }
    };
    document.addEventListener('mousedown', handleOutside);
    window.addEventListener('keydown', handleEsc);
    return () => {
      document.removeEventListener('mousedown', handleOutside);
      window.removeEventListener('keydown', handleEsc);
    };
  }, [isTopKOpen, isRepoPopoverOpen]);

  // 1. Fetch Project Details
  const { data: project } = useQuery({
    queryKey: ['project', projectId],
    queryFn: () => projectService.get(projectId!),
    enabled: !!projectId,
  });

  // 1b. Fetch Scope of active conversation (D40: Multi-repo in conversation)
  const { data: scopeRepos = [] } = useQuery({
    queryKey: ['conversation-scope', conversationId],
    queryFn: () => chatService.getScope(conversationId!),
    enabled: !!conversationId,
  });

  const allProjectRepos = project?.repositories || [];
  const readyProjectRepos = allProjectRepos.filter((r) => r.status === 'ready');

  // User's explicitly chosen repositories to chat with (1, multiple, or all)
  const [selectedRepoIds, setSelectedRepoIds] = useState<string[]>(() => {
    if (typeof window === 'undefined') return [];
    try {
      const saved = localStorage.getItem(`codeinsight_chat_selected_repos_${projectId}`);
      if (saved) {
        const parsed = JSON.parse(saved);
        if (Array.isArray(parsed) && parsed.length > 0) return parsed;
      }
    } catch {
      // ignore
    }
    return [];
  });

  // Automatically keep selectedRepoIds in sync with project repositories
  useEffect(() => {
    if (readyProjectRepos.length === 0) return;

    setSelectedRepoIds((prev) => {
      const valid = prev.filter((id) => readyProjectRepos.some((r) => r.id === id));
      if (valid.length > 0) return valid;
      return readyProjectRepos.map((r) => r.id);
    });
  }, [project?.repositories]);

  // Save selectedRepoIds to localStorage
  useEffect(() => {
    if (projectId && selectedRepoIds.length > 0) {
      try {
        localStorage.setItem(`codeinsight_chat_selected_repos_${projectId}`, JSON.stringify(selectedRepoIds));
      } catch {
        // ignore
      }
    }
  }, [projectId, selectedRepoIds]);

  // Handlers for switching/toggling repos
  const handleToggleRepo = async (repoId: string) => {
    let nextIds: string[];
    if (selectedRepoIds.includes(repoId)) {
      if (selectedRepoIds.length === 1) {
        toast.info('Cần chọn ít nhất một repository để đặt câu hỏi.');
        return;
      }
      nextIds = selectedRepoIds.filter((id) => id !== repoId);
    } else {
      nextIds = [...selectedRepoIds, repoId];
      if (conversationId && !scopeRepos.some((s) => s.repositoryId === repoId)) {
        if (scopeRepos.length >= 5) {
          toast.warning('Một hội thoại hỗ trợ tối đa 5 repositories cùng lúc.');
          return;
        }
        try {
          await chatService.addRepoToScope(conversationId, repoId);
          queryClient.invalidateQueries({ queryKey: ['conversation-scope', conversationId] });
        } catch (err) {
          toast.error(getErrorMessage(err).message);
          return;
        }
      }
    }
    setSelectedRepoIds(nextIds);
  };

  const handleSelectAllRepos = async () => {
    const allIds = readyProjectRepos.map((r) => r.id);
    setSelectedRepoIds(allIds);

    if (conversationId) {
      const missing = readyProjectRepos.filter((r) => !scopeRepos.some((s) => s.repositoryId === r.id));
      for (const m of missing.slice(0, 5 - scopeRepos.length)) {
        try {
          await chatService.addRepoToScope(conversationId, m.id);
        } catch {
          // ignore
        }
      }
      queryClient.invalidateQueries({ queryKey: ['conversation-scope', conversationId] });
    }
  };

  const handleSelectOnlyRepo = async (repoId: string) => {
    setSelectedRepoIds([repoId]);
    if (conversationId && !scopeRepos.some((s) => s.repositoryId === repoId)) {
      if (scopeRepos.length < 5) {
        try {
          await chatService.addRepoToScope(conversationId, repoId);
          queryClient.invalidateQueries({ queryKey: ['conversation-scope', conversationId] });
        } catch {
          // ignore
        }
      }
    }
  };

  const activeRepo = project?.repositories.find((r) => r.isActive) || project?.repositories[0];
  const isRepoReady =
    readyProjectRepos.length > 0 && selectedRepoIds.length > 0;
  const getRepoName = (url?: string) => (url ? url.replace('https://github.com/', '') : 'Repository');

  // Active polling on indexing activeRepo via GET /api/repositories/{id}
  useEffect(() => {
    if (!activeRepo || activeRepo.status === 'ready' || activeRepo.status === 'failed') return;

    let isMounted = true;
    const interval = setInterval(async () => {
      try {
        const updated = await repositoryService.getStatus(activeRepo.id);
        if (!isMounted) return;
        if (updated.status !== activeRepo.status) {
          queryClient.invalidateQueries({ queryKey: ['project', projectId] });
          if (updated.status === 'ready') {
            addNotification({
              sender: 'AI Indexer',
              text: 'Repository đã hoàn tất Indexing! Bạn có thể bắt đầu đặt câu hỏi.',
              gradient: 'linear-gradient(140deg,#10B981,#059669)',
              emoji: '⚡',
              isRag: true,
              href: `/projects/${projectId}/chat`,
            });
          } else if (updated.status === 'failed') {
            toast.error(`Repository index thất bại: ${updated.errorCode || 'Lỗi không xác định'}`);
          }
        }
      } catch {
        // ignore transient errors while polling
      }
    }, 2000);

    return () => {
      isMounted = false;
      clearInterval(interval);
    };
  }, [activeRepo?.id, activeRepo?.status, projectId, queryClient]);

  // 2. Fetch Conversations
  const { data: conversations = [], isLoading: isConvsLoading } = useQuery({
    queryKey: ['conversations', projectId],
    queryFn: () => chatService.listConversations(projectId!),
    enabled: !!projectId,
  });

  // Navigate to first conversation if none selected
  useEffect(() => {
    if (!conversationId && conversations.length > 0) {
      navigate(`/projects/${projectId}/chat/${conversations[0].id}`, { replace: true });
    }
  }, [conversationId, conversations, navigate, projectId]);

  const activeConversation = conversations.find((c) => c.id === conversationId);

  // 3. Fetch Messages
  const { data: messages = [], isLoading: isMessagesLoading } = useQuery({
    queryKey: ['messages', conversationId],
    queryFn: () => chatService.getMessages(conversationId!),
    enabled: !!conversationId,
  });

  // Auto scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Create Conversation (supports initialRepositoryId and auto-populates all selected repos)
  const createConvMutation = useMutation({
    mutationFn: async (data?: string | { title?: string; initialRepositoryId?: string }) => {
      const readyRepos = (project?.repositories || []).filter((r) => r.status === 'ready');
      const title = typeof data === 'string' ? data : data?.title;
      const initialRepoId =
        typeof data === 'object' && data?.initialRepositoryId
          ? data.initialRepositoryId
          : selectedRepoIds[0] || readyRepos[0]?.id || activeRepo?.id;

      const newConv = await chatService.createConversation(projectId!, {
        title,
        initialRepositoryId: initialRepoId,
      });

      // Auto-populate other selected repos into the newly created conversation scope
      const otherSelected = selectedRepoIds.filter((id) => id !== initialRepoId).slice(0, 4);
      for (const extraId of otherSelected) {
        try {
          await chatService.addRepoToScope(newConv.id, extraId);
        } catch {
          // ignore scope error during initial creation
        }
      }

      return newConv;
    },
    onSuccess: (newConv) => {
      queryClient.invalidateQueries({ queryKey: ['conversations', projectId] });
      queryClient.invalidateQueries({ queryKey: ['conversation-scope', newConv.id] });
      navigate(`/projects/${projectId}/chat/${newConv.id}`);
      toast.success('Đã tạo cuộc trò chuyện mới.');
    },
    onError: (err) => {
      toast.error(getErrorMessage(err).message);
    },
  });

  // Rename Conversation
  const renameConvMutation = useMutation({
    mutationFn: ({ id, title }: { id: string; title: string }) =>
      chatService.renameConversation(id, { title }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['conversations', projectId] });
      setIsRenameOpen(false);
      toast.success('Đã cập nhật tiêu đề.');
    },
    onError: (err) => {
      toast.error(getErrorMessage(err).message);
    },
  });

  // Delete Conversation
  const deleteConvMutation = useMutation({
    mutationFn: (id: string) => chatService.deleteConversation(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['conversations', projectId] });
      toast.success('Đã xóa cuộc trò chuyện.');
      navigate(`/projects/${projectId}/chat`);
    },
    onError: (err) => {
      toast.error(getErrorMessage(err).message);
    },
  });

  // Ask Question
  const askMutation = useMutation({
    mutationFn: async ({
      convId,
      q,
      k,
      focusIds,
    }: {
      convId: string;
      q: string;
      k: number;
      focusIds?: string[];
    }) => {
      return chatService.ask(convId, {
        question: q,
        topK: k,
        focusRepositoryIds: focusIds && focusIds.length > 0 ? focusIds : undefined,
      });
    },
  });

  const handleSend = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const q = question.trim();
    if (!q || isSending || askMutation.isPending || !isRepoReady) return;

    try {
      setIsSending(true);
      let targetConvId = conversationId;

      // 1. Create conversation first if user started from /chat without an existing ID
      if (!targetConvId) {
        const initialRepoId = selectedRepoIds[0] || readyProjectRepos[0]?.id || activeRepo?.id;
        const created = await chatService.createConversation(projectId!, {
          initialRepositoryId: initialRepoId,
        });
        targetConvId = created.id;

        // Auto-add other selected repos into the newly created conversation scope (up to 5)
        const otherSelected = selectedRepoIds.filter((id) => id !== initialRepoId).slice(0, 4);
        for (const extraId of otherSelected) {
          try {
            await chatService.addRepoToScope(targetConvId, extraId);
          } catch {
            // ignore scope error during initial creation
          }
        }
        queryClient.invalidateQueries({ queryKey: ['conversations', projectId] });
      } else {
        // If conversation already exists, ensure all selected repos are in the scope
        const currentScope = scopeRepos.length > 0 ? scopeRepos : await chatService.getScope(targetConvId);
        const currentScopeIds = currentScope.map((s) => s.repositoryId);
        for (const repoId of selectedRepoIds) {
          if (!currentScopeIds.includes(repoId) && currentScopeIds.length < 5) {
            try {
              await chatService.addRepoToScope(targetConvId, repoId);
              currentScopeIds.push(repoId);
            } catch {
              // ignore
            }
          }
        }
      }

      // 2. Clear input before query
      setQuestion('');

      // 3. Ask question:
      // In D40 multi-repo query API:
      // If focusRepositoryIds is omitted or empty, backend searches all repos in the conversation's scope.
      // If the user selected a specific subset of repos (e.g. only 1 or 2 repos), we pass selectedRepoIds as focusRepositoryIds.
      const currentScope = scopeRepos.length > 0 ? scopeRepos : await chatService.getScope(targetConvId);
      const scopeIds = currentScope.map((s) => s.repositoryId);
      const isSelectingAllScope =
        scopeIds.length > 0 &&
        scopeIds.every((id) => selectedRepoIds.includes(id)) &&
        selectedRepoIds.length >= scopeIds.length;

      const focusIdsToSend = isSelectingAllScope ? undefined : selectedRepoIds;

      const result = await askMutation.mutateAsync({
        convId: targetConvId,
        q,
        k: topK,
        focusIds: focusIdsToSend,
      });

      // 4. Invalidate queries for the specific active conversation
      queryClient.invalidateQueries({ queryKey: ['messages', targetConvId] });
      queryClient.invalidateQueries({ queryKey: ['conversations', projectId] });
      queryClient.invalidateQueries({ queryKey: ['conversation-scope', targetConvId] });

      // 5. Update route URL if was newly created
      if (!conversationId) {
        navigate(`/projects/${projectId}/chat/${targetConvId}`, { replace: true });
      }

      const assistantMsg = result.assistantMessage || result.assistant;
      if (assistantMsg?.citations && assistantMsg.citations.length > 0) {
        setSelectedCitation(assistantMsg.citations[0]);
      }
      if (assistantMsg?.errorCode) {
        toast.error(`RAG phản hồi lỗi: ${assistantMsg.errorCode}`);
      } else {
        toast.success('Đã nhận được câu trả lời.');
      }
    } catch (err: unknown) {
      toast.error(getErrorMessage(err).message);
    } finally {
      setIsSending(false);
    }
  };

  const handleCitationClick = (citation: CitationDto) => {
    setSelectedCitation(citation);
    setIsDrawerOpen(true);
  };

  const latestAssistantMessage = [...messages].reverse().find((m) => m.role === 'assistant');
  const latestCitations = latestAssistantMessage?.citations || [];

  const filteredConversations = conversations.filter((c) =>
    c.title.toLowerCase().includes(searchConvQuery.toLowerCase())
  );

  const {
    containerRef: convContainerRef,
    indicatorStyle: convIndicatorStyle,
  } = useSlidingIndicator(conversationId, 'vertical', [
    filteredConversations.length,
    isConvsLoading,
    searchConvQuery,
  ]);

  return (
    <>
      <Header
        breadcrumbs={[
          { label: 'Projects', href: '/projects' },
          { label: project?.name || 'Project', href: `/projects/${projectId}` },
          { label: 'Chat' },
        ]}
      />

      <div className="pt-14 flex flex-1 h-screen overflow-hidden bg-background text-foreground relative">
        {/* Mobile Backdrop for Conversation History */}
        {isMobileHistoryOpen && (
          <div
            className="fixed inset-0 top-14 z-30 bg-black/50 md:hidden animate-overlay-enter"
            onClick={() => setIsMobileHistoryOpen(false)}
            aria-hidden="true"
          />
        )}

        {/* Sidebar: Conversation History */}
        <aside
          style={{
            width: isMobileHistoryOpen ? undefined : `${convSidebarWidth}px`,
          }}
          className={cn(
            'bg-card border-r border-border flex flex-col justify-between shrink-0 select-none',
            isMobileHistoryOpen
              ? 'fixed inset-y-0 top-14 left-0 z-40 flex shadow-2xl animate-sheet-left w-64 md:static md:shadow-none'
              : isConvSidebarCollapsed
                ? 'hidden'
                : 'hidden md:flex',
            isResizingConv ? 'transition-none select-none' : 'transition-[width] duration-150 ease-out'
          )}
        >
          {/* Top Actions */}
          <div className="p-3 flex flex-col gap-2 border-b border-border">
            <button
              type="button"
              onClick={() => createConvMutation.mutate(undefined)}
              disabled={createConvMutation.isPending}
              className="w-full h-8 px-2.5 rounded-md bg-foreground text-background text-xs font-medium flex items-center justify-between hover:bg-foreground/90 transition-colors shadow-xs motion-press cursor-pointer"
            >
              <div className="flex items-center gap-1.5">
                <Plus className="w-3.5 h-3.5" />
                <span>New Chat</span>
              </div>
            </button>
            <div className="relative">
              <Search className="w-3 h-3 absolute left-2.5 top-1/2 -translate-y-1/2 text-muted-foreground pointer-events-none" />
              <input
                type="text"
                placeholder="Search chats..."
                value={searchConvQuery}
                onChange={(e) => setSearchConvQuery(e.target.value)}
                className="w-full bg-background border border-border rounded-md pl-7 pr-2 py-1 text-xs text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-primary transition-colors"
              />
            </div>
          </div>

          {/* Conversations List with Animate UI Sliding Indicator */}
          <div
            ref={convContainerRef}
            className="relative flex-1 overflow-y-auto p-2 flex flex-col gap-0.5 isolate"
          >
            {!isConvsLoading && filteredConversations.length > 0 && (
              <div
                aria-hidden="true"
                className="pointer-events-none absolute top-0 left-2 right-2 rounded-md bg-accent/85 border border-border/60 shadow-xs z-[1]"
                style={convIndicatorStyle}
              >
                <span className="absolute left-0 top-1/2 -translate-y-1/2 w-[3px] h-3.5 rounded-r-full bg-primary" />
              </div>
            )}

            {isConvsLoading ? (
              <div className="p-4 text-center text-xs text-muted-foreground">Loading...</div>
            ) : filteredConversations.length === 0 ? (
              <div className="p-6 text-center text-xs text-muted-foreground">
                No conversations yet.
              </div>
            ) : (
              filteredConversations.map((conv) => {
                const isActive = conv.id === conversationId;
                return (
                  <div
                    key={conv.id}
                    data-indicator-id={conv.id}
                    onClick={() => {
                      navigate(`/projects/${projectId}/chat/${conv.id}`);
                      setIsMobileHistoryOpen(false);
                    }}
                    className={`group relative z-[2] flex items-center justify-between p-2 rounded-md cursor-pointer transition-colors duration-150 motion-card-press text-xs ${isActive
                        ? 'text-accent-foreground font-semibold'
                        : 'text-muted-foreground hover:bg-muted/40 hover:text-foreground'
                      }`}
                  >
                    <div className="flex items-center gap-2 min-w-0 pl-1">
                      <MessageSquare
                        className={`w-3.5 h-3.5 shrink-0 transition-colors ${isActive ? 'text-primary' : 'text-muted-foreground group-hover:text-foreground'
                          }`}
                      />
                      <span className="truncate">{conv.title}</span>
                    </div>

                    <div className="flex items-center gap-0.5 opacity-0 group-hover:opacity-100 focus-within:opacity-100 transition-opacity duration-150">
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          setRenameTargetId(conv.id);
                          setNewTitle(conv.title);
                          setIsRenameOpen(true);
                        }}
                        className="p-1 rounded hover:text-foreground text-muted-foreground transition-colors motion-press"
                        title="Rename"
                      >
                        <Edit2 className="w-3 h-3" />
                      </button>
                      <button
                        type="button"
                        onClick={async (e) => {
                          e.stopPropagation();
                          const ok = await confirm({
                            title: 'Xóa cuộc hội thoại?',
                            description: `Bạn có chắc muốn xóa cuộc hội thoại "${conv.title}"? Toàn bộ lịch sử tin nhắn và trích dẫn sẽ bị xóa vĩnh viễn.`,
                            confirmText: 'Xóa hội thoại',
                            variant: 'danger',
                            iconType: 'trash',
                          });
                          if (ok) {
                            deleteConvMutation.mutate(conv.id);
                          }
                        }}
                        className="p-1 rounded hover:text-destructive text-muted-foreground transition-colors motion-press"
                        title="Delete"
                      >
                        <Trash2 className="w-3 h-3" />
                      </button>
                    </div>
                  </div>
                );
              })
            )}
          </div>

          {/* Active Repo Info */}
          {activeRepo && (
            <div className="p-3 bg-card border-t border-border text-xs">
              <span className="text-[10px] text-muted-foreground uppercase font-medium tracking-wider">Indexed Repo</span>
              <div className="text-foreground font-medium truncate mt-0.5">{getRepoName(activeRepo.repoUrl)}</div>
              <div className="text-muted-foreground text-[11px] font-mono">{activeRepo.ref || 'main'}</div>
            </div>
          )}
        </aside>

        {/* Desktop Resizer Divider */}
        {!isConvSidebarCollapsed && (
          <div
            role="separator"
            aria-orientation="vertical"
            aria-label="Kéo để điều chỉnh kích thước danh sách hội thoại"
            aria-valuenow={convSidebarWidth}
            aria-valuemin={180}
            aria-valuemax={500}
            tabIndex={0}
            onMouseDown={handleStartResize}
            onDoubleClick={handleResetSidebarWidth}
            onKeyDown={(e) => {
              if (e.key === 'ArrowLeft') {
                e.preventDefault();
                const next = Math.max(convSidebarWidth - 16, 180);
                setConvSidebarWidth(next);
                try {
                  localStorage.setItem('codeinsight_chat_conv_sidebar_width', String(next));
                } catch {
                  // ignore
                }
              } else if (e.key === 'ArrowRight') {
                e.preventDefault();
                const next = Math.min(convSidebarWidth + 16, 500);
                setConvSidebarWidth(next);
                try {
                  localStorage.setItem('codeinsight_chat_conv_sidebar_width', String(next));
                } catch {
                  // ignore
                }
              }
            }}
            title="Kéo để thay đổi độ rộng (180px - 500px), nhấp đúp để đặt lại 256px"
            className={cn(
              'hidden md:flex relative items-center justify-center w-2 -ml-1 cursor-col-resize z-20 group shrink-0 select-none transition-colors duration-150',
              isResizingConv ? 'bg-primary/40' : 'hover:bg-primary/20'
            )}
          >
            <div
              className={cn(
                'w-[2px] h-8 rounded-full bg-border group-hover:bg-primary group-hover:h-12 transition-all duration-200',
                isResizingConv && 'bg-primary h-16 w-1'
              )}
            />
          </div>
        )}

        {/* Global mouse tracker overlay while resizing */}
        {isResizingConv && (
          <div
            className="fixed inset-0 z-50 cursor-col-resize select-none pointer-events-auto"
            aria-hidden="true"
          />
        )}

        {/* Main Chat Panel */}
        <main id="main-content" className="flex-1 flex flex-col h-full min-w-0 bg-background">
          {/* Subheader */}
          <div className="min-h-12 py-1.5 px-3 sm:px-6 flex items-center justify-between gap-2 border-b border-border shrink-0 bg-background">
            <div className="flex items-center gap-2 min-w-0">
              {/* Mobile Chats Drawer Toggle */}
              <button
                type="button"
                onClick={() => setIsMobileHistoryOpen((v) => !v)}
                className="md:hidden inline-flex items-center gap-1 px-2 py-1 rounded-md bg-card hover:bg-accent text-foreground text-xs border border-border motion-press shrink-0 cursor-pointer"
                aria-label="Toggle conversation history"
              >
                <MessageSquare className="w-3.5 h-3.5 text-muted-foreground" />
                <span>Chats</span>
              </button>

              {/* Desktop Conversation Panel Toggle */}
              <button
                type="button"
                onClick={() => setIsConvSidebarCollapsed((v) => !v)}
                className={cn(
                  'hidden md:inline-flex items-center gap-1.5 px-2 py-1 rounded-md text-xs font-medium text-muted-foreground hover:text-foreground hover:bg-muted/60 transition-colors motion-press cursor-pointer border border-border/60',
                  isConvSidebarCollapsed && 'text-primary bg-primary/10 border-primary/30'
                )}
                aria-label={isConvSidebarCollapsed ? 'Mở danh sách hội thoại' : 'Thu gọn danh sách hội thoại'}
                title={isConvSidebarCollapsed ? 'Mở danh sách hội thoại' : 'Thu gọn danh sách hội thoại'}
              >
                <PanelLeft className="w-3.5 h-3.5" />
                <span>Chats</span>
              </button>

              <span className="text-xs font-semibold text-foreground truncate">
                {activeConversation?.title || 'Chat'}
              </span>
              {activeConversation && (
                <button
                  type="button"
                  onClick={() => {
                    setRenameTargetId(activeConversation.id);
                    setNewTitle(activeConversation.title);
                    setIsRenameOpen(true);
                  }}
                  className="p-1 rounded text-muted-foreground hover:text-foreground transition-colors motion-press cursor-pointer"
                  title="Rename title"
                >
                  <Edit2 className="w-3 h-3" />
                </button>
              )}
            </div>

            {/* Controls */}
            <div className="flex items-center gap-2">
              {/* Top-K Selector */}
              <div className="relative" ref={topKRef}>
                <button
                  type="button"
                  onClick={() => setIsTopKOpen(!isTopKOpen)}
                  aria-expanded={isTopKOpen}
                  aria-haspopup="true"
                  className="inline-flex items-center gap-1.5 px-2 py-1 rounded-md bg-card hover:bg-accent text-muted-foreground hover:text-foreground font-mono text-[11px] border border-border transition-colors motion-press cursor-pointer"
                  title="Retrieval Depth"
                >
                  <SlidersHorizontal className="w-3 h-3" />
                  <span>Top-{topK}</span>
                </button>

                {isTopKOpen && (
                  <div className="absolute right-0 top-full mt-1.5 w-48 p-3 rounded-lg bg-popover shadow-lg border border-border z-30 flex flex-col gap-2 animate-popover-enter origin-top-right">
                    <div className="flex justify-between text-xs">
                      <span>Top-K Chunks</span>
                      <span className="font-semibold">{topK}</span>
                    </div>
                    <input
                      type="range"
                      min={3}
                      max={20}
                      value={topK}
                      onChange={(e) => setTopK(Number(e.target.value))}
                      className="w-full accent-foreground cursor-pointer"
                    />
                  </div>
                )}
              </div>

              {/* Code Explorer Link */}
              <button
                type="button"
                onClick={() => navigate(`/projects/${projectId}/explorer`)}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-card hover:bg-accent text-foreground text-xs border border-border transition-colors motion-press cursor-pointer"
              >
                <Code2 className="w-3.5 h-3.5 text-muted-foreground" />
                <span className="hidden sm:inline">Code Explorer</span>
              </button>

              {/* Citations Button */}
              {latestCitations.length > 0 && (
                <button
                  type="button"
                  onClick={() => {
                    setSelectedCitation(latestCitations[0]);
                    setIsDrawerOpen(!isDrawerOpen);
                  }}
                  className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-foreground hover:bg-foreground/90 text-background text-xs font-medium shadow-xs transition-colors motion-press cursor-pointer"
                >
                  <BookOpen className="w-3 h-3" />
                  <span>Citations ({latestCitations.length})</span>
                </button>
              )}
            </div>
          </div>

          {/* Indexing Pipeline Banner */}
          {activeRepo && !isRepoReady && (
            <div className="bg-muted/40 border-b border-border px-4 py-3 shrink-0">
              <div className="max-w-4xl mx-auto flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-2 text-xs text-amber-500 font-medium">
                    <Loader2 className="w-3.5 h-3.5 animate-spin shrink-0" />
                    <span>Đang tự động index repository: <strong className="text-foreground font-mono">{getRepoName(activeRepo.repoUrl)}</strong></span>
                  </div>
                  <IndexingPipelineStepper repo={activeRepo} />
                </div>
                <button
                  type="button"
                  onClick={() => navigate(`/projects/${projectId}`)}
                  className="text-xs text-muted-foreground hover:text-foreground underline shrink-0 sm:self-center"
                >
                  Chi tiết Project
                </button>
              </div>
            </div>
          )}

          {!activeRepo && (
            <div className="bg-amber-500/10 border-b border-amber-500/20 px-6 py-2.5 flex items-center justify-between text-xs text-amber-500 shrink-0">
              <div className="flex items-center gap-2">
                <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                <span>Dự án chưa có repository nào. Hãy import một repository GitHub để bắt đầu chat.</span>
              </div>
              <button
                type="button"
                onClick={() => navigate(`/projects/${projectId}`)}
                className="underline text-xs font-medium"
              >
                Import ngay
              </button>
            </div>
          )}

          {/* Messages Container */}
          <div className="flex-1 overflow-y-auto px-4 md:px-8 py-6 flex flex-col gap-5 max-w-4xl w-full mx-auto">
            {isMessagesLoading ? (
              <div className="flex-1 flex items-center justify-center">
                <Loader2 className="w-5 h-5 animate-spin text-muted-foreground" />
              </div>
            ) : messages.length === 0 ? (
              <div className="flex-1 flex flex-col items-center justify-center text-center max-w-md mx-auto gap-4 my-auto">
                <div className="w-10 h-10 rounded-lg bg-card border border-border flex items-center justify-center text-muted-foreground">
                  <Sparkles className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-foreground">Codebase Assistant</h3>
                  <p className="text-xs text-muted-foreground mt-1">
                    Ask questions grounded directly in your source code repository with verifiable citations.
                  </p>
                </div>
                <div className="flex flex-col gap-2 w-full text-left text-xs mt-2">
                  {[
                    'Dự án này làm gì và có những cấu trúc module chính nào?',
                    'Luồng xác thực token và xử lý phân quyền được cấu hình ở đâu?',
                    'Mô tả các API contracts và luồng tương tác database chính?',
                  ].map((sample, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => setQuestion(sample)}
                      className="p-2.5 rounded-md bg-card hover:bg-accent border border-border hover:border-border/80 text-muted-foreground hover:text-foreground transition-colors motion-card-press text-left cursor-pointer"
                    >
                      {sample}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((msg) => (
                <MessageItem
                  key={msg.id}
                  message={msg}
                  onCitationClick={handleCitationClick}
                  userEmail={user?.email}
                  projectId={projectId}
                />
              ))
            )}

            {/* In-progress AI Thinking indicator (Lucian Element #078 / #083) */}
            {(isSending || askMutation.isPending) && <AiThinkingIndicator />}

            <div ref={messagesEndRef} />
          </div>

          {/* Input Form Bar */}
          <div className="px-4 pb-4 pt-2 bg-background shrink-0">
            <div className="max-w-4xl mx-auto flex flex-col gap-1.5">
              <form
                onSubmit={handleSend}
                className="rounded-xl bg-card border border-border focus-within:border-primary/60 focus-within:ring-1 focus-within:ring-primary/20 transition-all duration-150"
              >
                <textarea
                  rows={2}
                  disabled={!isRepoReady || isSending || askMutation.isPending}
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  aria-label="Câu hỏi tra cứu codebase"
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                      e.preventDefault();
                      handleSend();
                    }
                  }}
                  placeholder={
                    isRepoReady
                      ? 'Ask a question about the codebase...'
                      : 'Repository is indexing, please wait...'
                  }
                  className="w-full px-3.5 pt-3 pb-1.5 bg-transparent text-foreground placeholder:text-muted-foreground text-xs sm:text-sm border-0 focus:outline-none focus:ring-0 resize-none disabled:opacity-50"
                />

                {/* Composer Bottom Toolbar */}
                <div className="px-2.5 pb-2.5 pt-1 flex items-center justify-between gap-2">
                  {/* Left: Repository Context Picker (Cursor / Linear Style) */}
                  <div className="flex items-center gap-1.5 min-w-0">
                    {allProjectRepos.length > 0 && (
                      <div className="relative" ref={repoPopoverRef}>
                        <button
                          type="button"
                          onClick={() => allProjectRepos.length > 1 && setIsRepoPopoverOpen((v) => !v)}
                          aria-expanded={allProjectRepos.length > 1 ? isRepoPopoverOpen : undefined}
                          aria-haspopup={allProjectRepos.length > 1 ? 'listbox' : undefined}
                          className={cn(
                            'inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-medium border border-border/80 bg-background/70 text-foreground transition-colors duration-150 select-none max-w-[260px] sm:max-w-[340px] focus-visible:ring-1 focus-visible:ring-primary focus-visible:outline-none',
                            allProjectRepos.length > 1
                              ? 'hover:bg-accent cursor-pointer motion-press'
                              : 'cursor-default text-muted-foreground'
                          )}
                          title="Chọn repository để hỏi đáp"
                        >
                          <GitFork className="w-3.5 h-3.5 text-muted-foreground shrink-0" />
                          <span className="truncate font-mono text-[11px]">
                            {(() => {
                              if (readyProjectRepos.length === 0) {
                                return 'Đang index...';
                              }
                              if (selectedRepoIds.length === readyProjectRepos.length && readyProjectRepos.length > 1) {
                                return `Tất cả repos (${readyProjectRepos.length})`;
                              }
                              if (selectedRepoIds.length === 1) {
                                const r = allProjectRepos.find((x) => x.id === selectedRepoIds[0]);
                                return getRepoName(r?.repoUrl);
                              }
                              const first = allProjectRepos.find((x) => x.id === selectedRepoIds[0]);
                              return `${getRepoName(first?.repoUrl)} +${selectedRepoIds.length - 1}`;
                            })()}
                          </span>
                          {allProjectRepos.length > 1 && (
                            <ChevronDown
                              className={cn(
                                'w-3 h-3 text-muted-foreground shrink-0 transition-transform duration-150',
                                isRepoPopoverOpen && 'rotate-180'
                              )}
                            />
                          )}
                        </button>

                        {/* Repository Selection Popover */}
                        {isRepoPopoverOpen && allProjectRepos.length > 1 && (
                          <div
                            role="listbox"
                            aria-label="Chọn repositories"
                            className="absolute left-0 bottom-full mb-2 w-72 sm:w-80 rounded-lg bg-popover border border-border shadow-xl z-30 overflow-hidden animate-popover-enter origin-bottom-left"
                          >
                            {/* Header */}
                            <div className="px-3 py-2 border-b border-border flex items-center justify-between bg-muted/30">
                              <span className="text-[11px] font-medium text-muted-foreground">
                                Phạm vi tìm kiếm
                              </span>
                              <span className="text-[11px] font-mono text-muted-foreground">
                                {selectedRepoIds.length}/{readyProjectRepos.length}
                              </span>
                            </div>

                            <div className="p-1.5 flex flex-col gap-0.5 max-h-64 overflow-y-auto">
                              {/* Select All Option */}
                              {readyProjectRepos.length > 1 && (
                                <>
                                  <button
                                    type="button"
                                    onClick={handleSelectAllRepos}
                                    className={cn(
                                      'w-full flex items-center justify-between px-2.5 py-2 rounded-md text-xs transition-colors duration-150 cursor-pointer motion-press',
                                      selectedRepoIds.length === readyProjectRepos.length
                                        ? 'bg-accent text-foreground font-medium'
                                        : 'text-muted-foreground hover:text-foreground hover:bg-accent/60'
                                    )}
                                  >
                                    <div className="flex items-center gap-2 min-w-0">
                                      <Layers className="w-3.5 h-3.5 text-primary shrink-0" />
                                      <span>Tất cả repositories ({readyProjectRepos.length})</span>
                                    </div>
                                    {selectedRepoIds.length === readyProjectRepos.length && (
                                      <Check className="w-3.5 h-3.5 text-primary shrink-0" />
                                    )}
                                  </button>
                                  <div className="h-px bg-border my-1 mx-1" />
                                </>
                              )}

                              {/* Individual Repo Rows */}
                              {allProjectRepos.map((repo) => {
                                const isReady = repo.status === 'ready';
                                const isSelected = selectedRepoIds.includes(repo.id);

                                return (
                                  <div
                                    key={repo.id}
                                    className={cn(
                                      'group flex items-center justify-between gap-2 px-2.5 py-1.5 rounded-md transition-colors duration-150',
                                      !isReady
                                        ? 'opacity-50 cursor-not-allowed'
                                        : isSelected
                                        ? 'bg-accent/70 text-foreground'
                                        : 'text-muted-foreground hover:text-foreground hover:bg-accent/50'
                                    )}
                                  >
                                    <button
                                      type="button"
                                      disabled={!isReady}
                                      onClick={() => handleToggleRepo(repo.id)}
                                      className={cn(
                                        'flex items-center gap-2.5 flex-1 min-w-0 text-left py-0.5',
                                        isReady ? 'cursor-pointer' : 'cursor-not-allowed'
                                      )}
                                    >
                                      {/* Clean Checkbox */}
                                      <span
                                        className={cn(
                                          'w-3.5 h-3.5 rounded-[4px] flex items-center justify-center border shrink-0 transition-colors duration-150',
                                          isSelected
                                            ? 'bg-primary border-primary text-primary-foreground'
                                            : 'border-border bg-background'
                                        )}
                                      >
                                        {isSelected && <Check className="w-2.5 h-2.5 stroke-[2.5]" />}
                                      </span>

                                      {/* Repo Info */}
                                      <div className="flex flex-col min-w-0 flex-1">
                                        <div className="flex items-center gap-1.5 min-w-0">
                                          <span
                                            className={cn(
                                              'w-1.5 h-1.5 rounded-full shrink-0',
                                              isReady
                                                ? 'bg-emerald-500'
                                                : repo.status !== 'failed'
                                                ? 'bg-amber-500 animate-pulse'
                                                : 'bg-destructive'
                                            )}
                                          />
                                          <span className="truncate font-mono text-xs text-foreground">
                                            {getRepoName(repo.repoUrl)}
                                          </span>
                                        </div>
                                        {repo.ref && (
                                          <span className="text-[11px] font-mono text-muted-foreground pl-3 truncate">
                                            {repo.ref}
                                          </span>
                                        )}
                                      </div>
                                    </button>

                                    {/* Fixed-slot Solo action (no layout shift) */}
                                    {isReady && (
                                      <button
                                        type="button"
                                        onClick={() => {
                                          handleSelectOnlyRepo(repo.id);
                                          setIsRepoPopoverOpen(false);
                                        }}
                                        className="opacity-0 group-hover:opacity-100 focus:opacity-100 transition-opacity duration-150 px-1.5 py-0.5 rounded text-[11px] font-medium text-primary hover:bg-primary/10 shrink-0 cursor-pointer"
                                        title="Chỉ tìm trong repository này"
                                      >
                                        Chỉ chọn
                                      </button>
                                    )}
                                  </div>
                                );
                              })}
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </div>

                  {/* Right: Meta + Send Button */}
                  <div className="flex items-center gap-2.5 shrink-0">
                    <span className="hidden sm:inline text-[11px] font-mono text-muted-foreground/70 select-none">
                      Enter ↵
                    </span>
                    <button
                      type="submit"
                      disabled={!question.trim() || isSending || askMutation.isPending || !isRepoReady}
                      className="inline-flex items-center justify-center w-8 h-8 rounded-lg bg-primary hover:bg-primary/90 text-primary-foreground disabled:opacity-30 transition-all duration-150 motion-press focus-visible:ring-1 focus-visible:ring-primary focus-visible:outline-none cursor-pointer disabled:cursor-not-allowed"
                      title="Gửi câu hỏi (Enter)"
                      aria-label="Gửi câu hỏi"
                    >
                      {isSending || askMutation.isPending ? (
                        <Loader2 className="w-4 h-4 animate-spin" />
                      ) : (
                        <Send className="w-3.5 h-3.5" />
                      )}
                    </button>
                  </div>
                </div>
              </form>

              <div className="flex items-center justify-between text-[11px] text-muted-foreground px-1">
                <span>Top-{topK} context chunks</span>
                <span>Deterministic citations with file &amp; line ranges</span>
              </div>
            </div>
          </div>
        </main>

        {/* Citations Drawer */}
        <CitationDrawer
          isOpen={isDrawerOpen}
          onClose={() => setIsDrawerOpen(false)}
          citation={selectedCitation}
          repositoryId={selectedCitation?.repositoryId || activeRepo?.id}
          projectId={projectId}
        />

        {/* Rename Conversation Modal */}
        <Modal
          isOpen={isRenameOpen}
          onClose={() => setIsRenameOpen(false)}
          title="Rename Conversation"
          maxWidth="sm"
        >
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const targetId = renameTargetId || conversationId;
              if (targetId && newTitle.trim()) {
                renameConvMutation.mutate({ id: targetId, title: newTitle.trim() });
              }
            }}
            className="flex flex-col gap-4"
          >
            <input
              type="text"
              required
              autoFocus
              value={newTitle}
              onChange={(e) => setNewTitle(e.target.value)}
              className="w-full px-3 py-1.5 rounded-md bg-muted text-foreground text-xs border border-border focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary focus-visible:border-primary transition-colors"
            />
            <div className="flex items-center justify-end gap-2 pt-3 border-t border-border">
              <button
                type="button"
                onClick={() => setIsRenameOpen(false)}
                className="px-3 py-1.5 rounded-md text-foreground hover:bg-accent text-xs transition-colors motion-press cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={renameConvMutation.isPending || !newTitle.trim()}
                className="px-3.5 py-1.5 rounded-md bg-primary text-primary-foreground text-xs font-semibold hover:bg-primary/90 transition-colors motion-press disabled:opacity-50 shadow-xs cursor-pointer"
              >
                Save
              </button>
            </div>
          </form>
        </Modal>
      </div>
    </>
  );
};
