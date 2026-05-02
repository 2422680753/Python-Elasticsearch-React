import { useState, useEffect, useRef, useCallback, useMemo } from 'react';

export function useDebounce(value, delay = 300) {
  const [debouncedValue, setDebouncedValue] = useState(value);

  useEffect(() => {
    const handler = setTimeout(() => {
      setDebouncedValue(value);
    }, delay);

    return () => {
      clearTimeout(handler);
    };
  }, [value, delay]);

  return debouncedValue;
}

export function useThrottle(callback, limit = 500) {
  const inThrottle = useRef(false);
  
  return useCallback((...args) => {
    if (!inThrottle.current) {
      callback(...args);
      inThrottle.current = true;
      setTimeout(() => {
        inThrottle.current = false;
      }, limit);
    }
  }, [callback, limit]);
}

export function useLazyLoad(options = {}) {
  const [isVisible, setIsVisible] = useState(false);
  const [hasLoaded, setHasLoaded] = useState(false);
  const ref = useRef(null);
  
  const defaultOptions = useMemo(() => ({
    root: null,
    rootMargin: '100px',
    threshold: 0.1,
    ...options
  }), [options]);

  useEffect(() => {
    const observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) {
        setIsVisible(true);
        if (!hasLoaded) {
          setHasLoaded(true);
        }
        if (ref.current) {
          observer.unobserve(ref.current);
        }
      }
    }, defaultOptions);

    if (ref.current) {
      observer.observe(ref.current);
    }

    return () => {
      if (ref.current) {
        observer.unobserve(ref.current);
      }
    };
  }, [defaultOptions, hasLoaded]);

  return [ref, isVisible, hasLoaded];
}

export function useInView(options = {}) {
  const [inView, setInView] = useState(false);
  const ref = useRef(null);
  
  const defaultOptions = useMemo(() => ({
    threshold: 0,
    ...options
  }), [options]);

  useEffect(() => {
    const observer = new IntersectionObserver(([entry]) => {
      setInView(entry.isIntersecting);
    }, defaultOptions);

    if (ref.current) {
      observer.observe(ref.current);
    }

    return () => {
      if (ref.current) {
        observer.unobserve(ref.current);
      }
    };
  }, [defaultOptions]);

  return [ref, inView];
}

export function usePerformance() {
  const [metrics, setMetrics] = useState({
    fcp: null,
    lcp: null,
    fid: null,
    cls: null,
    ttf: null
  });

  useEffect(() => {
    if (typeof window === 'undefined' || !window.performance) return;

    const observerOptions = {
      entryTypes: ['paint', 'largest-contentful-paint', 'first-input', 'layout-shift']
    };

    const observer = new PerformanceObserver((list) => {
      const entries = list.getEntries();
      
      entries.forEach((entry) => {
        if (entry.name === 'first-contentful-paint') {
          setMetrics(prev => ({ ...prev, fcp: entry.startTime }));
        }
        
        if (entry.entryType === 'largest-contentful-paint') {
          setMetrics(prev => ({ ...prev, lcp: entry.startTime }));
        }
        
        if (entry.entryType === 'first-input') {
          setMetrics(prev => ({ ...prev, fid: entry.processingStart - entry.startTime }));
        }
        
        if (entry.entryType === 'layout-shift' && !entry.hadRecentInput) {
          setMetrics(prev => ({ ...prev, cls: (prev.cls || 0) + entry.value }));
        }
      });
    });

    try {
      observer.observe(observerOptions);
    } catch (e) {
      console.log('PerformanceObserver not supported');
    }

    return () => {
      try {
        observer.disconnect();
      } catch (e) {}
    };
  }, []);

  const logMetrics = useCallback(() => {
    console.log('Performance Metrics:', {
      'First Contentful Paint (ms)': metrics.fcp,
      'Largest Contentful Paint (ms)': metrics.lcp,
      'First Input Delay (ms)': metrics.fid,
      'Cumulative Layout Shift': metrics.cls,
      'Time to Interactive (ms)': metrics.ttf
    });
  }, [metrics]);

  return { metrics, logMetrics };
}

export function usePreload() {
  const preloadedAssets = useRef(new Set());

  const preload = useCallback((url, type = 'script') => {
    if (preloadedAssets.current.has(url)) return;
    
    if (typeof document === 'undefined') return;
    
    const link = document.createElement('link');
    link.rel = 'preload';
    link.href = url;
    link.as = type;
    
    if (type === 'style') {
      link.rel = 'stylesheet';
    }
    
    document.head.appendChild(link);
    preloadedAssets.current.add(url);
  }, []);

  const prefetch = useCallback((url) => {
    if (preloadedAssets.current.has(url)) return;
    if (typeof document === 'undefined') return;
    
    const link = document.createElement('link');
    link.rel = 'prefetch';
    link.href = url;
    
    document.head.appendChild(link);
    preloadedAssets.current.add(url);
  }, []);

  const dnsPrefetch = useCallback((domain) => {
    if (preloadedAssets.current.has(`dns:${domain}`)) return;
    if (typeof document === 'undefined') return;
    
    const link = document.createElement('link');
    link.rel = 'dns-prefetch';
    link.href = domain;
    
    document.head.appendChild(link);
    preloadedAssets.current.add(`dns:${domain}`);
  }, []);

  const preconnect = useCallback((domain, crossorigin = true) => {
    if (preloadedAssets.current.has(`pre:${domain}`)) return;
    if (typeof document === 'undefined') return;
    
    const link = document.createElement('link');
    link.rel = 'preconnect';
    link.href = domain;
    if (crossorigin) {
      link.crossOrigin = 'anonymous';
    }
    
    document.head.appendChild(link);
    preloadedAssets.current.add(`pre:${domain}`);
  }, []);

  return { preload, prefetch, dnsPrefetch, preconnect };
}

export function useLocalStorage(key, initialValue) {
  const [storedValue, setStoredValue] = useState(() => {
    try {
      if (typeof window === 'undefined') {
        return initialValue;
      }
      const item = window.localStorage.getItem(key);
      return item ? JSON.parse(item) : initialValue;
    } catch (error) {
      console.error(`Error reading localStorage key "${key}":`, error);
      return initialValue;
    }
  });

  const setValue = useCallback((value) => {
    try {
      const valueToStore = value instanceof Function ? value(storedValue) : value;
      setStoredValue(valueToStore);
      
      if (typeof window !== 'undefined') {
        window.localStorage.setItem(key, JSON.stringify(valueToStore));
      }
    } catch (error) {
      console.error(`Error setting localStorage key "${key}":`, error);
    }
  }, [key, storedValue]);

  const removeValue = useCallback(() => {
    try {
      if (typeof window !== 'undefined') {
        window.localStorage.removeItem(key);
      }
      setStoredValue(initialValue);
    } catch (error) {
      console.error(`Error removing localStorage key "${key}":`, error);
    }
  }, [key, initialValue]);

  return [storedValue, setValue, removeValue];
}

export function useRequest(callback, options = {}) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  
  const abortControllerRef = useRef(null);

  const execute = useCallback(async (...args) => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    
    const abortController = new AbortController();
    abortControllerRef.current = abortController;
    
    setLoading(true);
    setError(null);
    
    try {
      const result = await callback(...args, {
        signal: abortController.signal
      });
      
      if (!abortController.signal.aborted) {
        setData(result);
        setError(null);
        if (options.onSuccess) {
          options.onSuccess(result);
        }
        return result;
      }
    } catch (err) {
      if (err.name !== 'AbortError') {
        setError(err);
        setData(null);
        if (options.onError) {
          options.onError(err);
        }
        throw err;
      }
    } finally {
      if (!abortController.signal.aborted) {
        setLoading(false);
      }
    }
    
    return null;
  }, [callback, options]);

  const cancel = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
  }, []);

  const reset = useCallback(() => {
    setData(null);
    setLoading(false);
    setError(null);
  }, []);

  useEffect(() => {
    return () => {
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }
    };
  }, []);

  return {
    data,
    loading,
    error,
    execute,
    cancel,
    reset
  };
}

export function useWindowSize() {
  const [windowSize, setWindowSize] = useState({
    width: typeof window !== 'undefined' ? window.innerWidth : 1200,
    height: typeof window !== 'undefined' ? window.innerHeight : 800,
  });

  useEffect(() => {
    if (typeof window === 'undefined') return;

    let ticking = false;
    
    const handleResize = () => {
      if (!ticking) {
        window.requestAnimationFrame(() => {
          setWindowSize({
            width: window.innerWidth,
            height: window.innerHeight,
          });
          ticking = false;
        });
        ticking = true;
      }
    };

    window.addEventListener('resize', handleResize, { passive: true });
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  return windowSize;
}

export function useIsMobile() {
  const windowSize = useWindowSize();
  return windowSize.width < 768;
}
