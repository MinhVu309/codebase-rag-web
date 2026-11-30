import { useEffect, useRef, useState } from 'react';

interface IndicatorMetrics {
  offset: number;
  size: number;
  opacity: number;
  isReady: boolean;
}

/**
 * Computes pixel-accurate offset & size for a sliding active indicator pill
 * inside an `isolate relative` container by matching `[data-indicator-id]`,
 * respecting `prefers-reduced-motion`.
 */
export function useSlidingIndicator(
  activeKey: string | undefined | null,
  orientation: 'horizontal' | 'vertical' = 'horizontal',
  deps: unknown[] = []
) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [style, setStyle] = useState<IndicatorMetrics>({
    offset: 0,
    size: 0,
    opacity: 0,
    isReady: false,
  });

  useEffect(() => {
    const updatePosition = () => {
      const container = containerRef.current;
      if (!activeKey || !container) {
        setStyle((prev) => ({ ...prev, opacity: 0 }));
        return;
      }
      const el = container.querySelector<HTMLElement>(
        `[data-indicator-id="${CSS.escape(activeKey)}"]`
      );
      if (el) {
        setStyle({
          offset: orientation === 'vertical' ? el.offsetTop : el.offsetLeft,
          size: orientation === 'vertical' ? el.offsetHeight : el.offsetWidth,
          opacity: 1,
          isReady: true,
        });
      } else {
        setStyle((prev) => ({ ...prev, opacity: 0 }));
      }
    };

    const timer = setTimeout(updatePosition, 10);
    const frame = requestAnimationFrame(updatePosition);

    let resizeObserver: ResizeObserver | null = null;
    if (containerRef.current) {
      resizeObserver = new ResizeObserver(updatePosition);
      resizeObserver.observe(containerRef.current);
    }

    window.addEventListener('resize', updatePosition);
    return () => {
      clearTimeout(timer);
      cancelAnimationFrame(frame);
      window.removeEventListener('resize', updatePosition);
      resizeObserver?.disconnect();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeKey, orientation, ...deps]);

  const prefersReducedMotion =
    typeof window !== 'undefined' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const indicatorStyle: React.CSSProperties =
    orientation === 'vertical'
      ? {
          transform: `translateY(${style.offset}px)`,
          height: `${style.size}px`,
          opacity: style.opacity,
          transition:
            style.isReady && !prefersReducedMotion
              ? 'transform 0.28s cubic-bezier(0.34, 1.35, 0.64, 1), height 0.2s cubic-bezier(0.4, 0, 0.2, 1), opacity 0.15s ease'
              : 'none',
        }
      : {
          transform: `translateX(${style.offset}px)`,
          width: `${style.size}px`,
          opacity: style.opacity,
          transition:
            style.isReady && !prefersReducedMotion
              ? 'transform 0.28s cubic-bezier(0.34, 1.35, 0.64, 1), width 0.2s cubic-bezier(0.4, 0, 0.2, 1), opacity 0.15s ease'
              : 'none',
        };

  return { containerRef, indicatorStyle };
}
