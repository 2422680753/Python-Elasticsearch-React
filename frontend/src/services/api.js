import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000/api';

class LRUCache {
  constructor(maxSize = 100, ttl = 60000) {
    this.cache = new Map();
    this.maxSize = maxSize;
    this.ttl = ttl;
  }

  get(key) {
    const item = this.cache.get(key);
    if (!item) return null;
    
    if (Date.now() - item.timestamp > this.ttl) {
      this.cache.delete(key);
      return null;
    }
    
    this.cache.delete(key);
    this.cache.set(key, item);
    
    return item.value;
  }

  set(key, value) {
    if (this.cache.has(key)) {
      this.cache.delete(key);
    }
    
    if (this.cache.size >= this.maxSize) {
      const firstKey = this.cache.keys().next().value;
      this.cache.delete(firstKey);
    }
    
    this.cache.set(key, {
      value,
      timestamp: Date.now()
    });
  }

  delete(key) {
    this.cache.delete(key);
  }

  clear() {
    this.cache.clear();
  }
}

const cache = new LRUCache(200, 30000);

const pendingRequests = new Map();

const createRequestKey = (method, url, params, data) => {
  const paramsStr = params ? JSON.stringify(params) : '';
  const dataStr = data ? JSON.stringify(data) : '';
  return `${method}:${url}:${paramsStr}:${dataStr}`;
};

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
  maxRedirects: 5,
});

api.interceptors.request.use(
  (config) => {
    const requestKey = createRequestKey(config.method, config.url, config.params, config.data);
    
    if (pendingRequests.has(requestKey)) {
      const controller = pendingRequests.get(requestKey);
      controller.abort();
    }
    
    const controller = new AbortController();
    config.signal = controller.signal;
    pendingRequests.set(requestKey, controller);
    
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

api.interceptors.response.use(
  (response) => {
    const { config } = response;
    const requestKey = createRequestKey(config.method, config.url, config.params, config.data);
    pendingRequests.delete(requestKey);
    return response;
  },
  (error) => {
    if (error.config) {
      const requestKey = createRequestKey(
        error.config.method, 
        error.config.url, 
        error.config.params, 
        error.config.data
      );
      pendingRequests.delete(requestKey);
    }
    
    if (error.code === 'ECONNABORTED' && error.message.includes('timeout')) {
      console.warn('请求超时，请重试');
    }
    
    return Promise.reject(error);
  }
);

const CACHEABLE_METHODS = ['GET'];

const apiWithCache = {
  get: async (url, config = {}, options = {}) => {
    const { useCache = true, cacheTtl } = options;
    
    if (!useCache) {
      return api.get(url, config);
    }
    
    const cacheKey = createRequestKey('GET', url, config?.params, null);
    const cached = cache.get(cacheKey);
    
    if (cached) {
      console.log(`缓存命中: ${url}`);
      return { ...cached, fromCache: true };
    }
    
    const response = await api.get(url, config);
    
    const cacheValue = {
      data: response.data,
      status: response.status,
      headers: response.headers,
    };
    
    cache.set(cacheKey, cacheValue);
    
    return response;
  },
  
  post: async (url, data, config = {}, options = {}) => {
    const { useCache = false } = options;
    
    if (useCache) {
      const cacheKey = createRequestKey('POST', url, config?.params, data);
      const cached = cache.get(cacheKey);
      
      if (cached) {
        console.log(`缓存命中: ${url}`);
        return { ...cached, fromCache: true };
      }
      
      const response = await api.post(url, data, config);
      cache.set(cacheKey, {
        data: response.data,
        status: response.status,
        headers: response.headers,
      });
      return response;
    }
    
    return api.post(url, data, config);
  },
  
  put: async (url, data, config = {}) => {
    cache.clear();
    return api.put(url, data, config);
  },
  
  delete: async (url, config = {}) => {
    cache.clear();
    return api.delete(url, config);
  },
  
  clearCache: () => {
    cache.clear();
    console.log('API缓存已清除');
  },
  
  invalidateCache: (pattern) => {
    if (pattern) {
      for (const key of cache.cache.keys()) {
        if (key.includes(pattern)) {
          cache.delete(key);
        }
      }
    }
  }
};

function debounce(func, wait) {
  let timeout;
  let lastArgs;
  let lastThis;
  
  return function executedFunction(...args) {
    const context = this;
    lastArgs = args;
    lastThis = context;
    
    if (timeout) {
      clearTimeout(timeout);
    }
    
    return new Promise((resolve) => {
      timeout = setTimeout(() => {
        timeout = null;
        const result = func.apply(lastThis, lastArgs);
        resolve(result);
      }, wait);
    });
  };
}

export const resumeApi = {
  upload: (formData) => {
    cache.clear();
    return apiWithCache.post('/upload-resume', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  },

  getAll: (page = 1, pageSize = 20) => {
    return apiWithCache.get('/resumes', {
      params: {
        page: page,
        page_size: pageSize
      }
    }, { useCache: true });
  },

  getById: (id) => {
    return apiWithCache.get(`/resumes/${id}`, {}, { useCache: true });
  },

  search: debounce((params) => {
    return apiWithCache.get('/search-candidates', { params }, { useCache: true });
  }, 300),
  
  searchImmediate: (params) => {
    return apiWithCache.get('/search-candidates', { params }, { useCache: true });
  },
};

export const jobApi = {
  create: (jobData) => {
    cache.clear();
    return apiWithCache.post('/jobs', jobData);
  },

  getAll: () => {
    return apiWithCache.get('/jobs', {}, { useCache: true });
  },

  getById: (id) => {
    return apiWithCache.get(`/jobs/${id}`, {}, { useCache: true });
  },

  matchCandidates: (jobId, topN = 10) => {
    return apiWithCache.get(`/jobs/${jobId}/match-candidates`, {
      params: { top_n: topN },
    }, { useCache: true });
  },
};

export const interviewApi = {
  sendInvitation: (data) => {
    return apiWithCache.post('/send-interview-invitation', data);
  },
};

export const cacheManager = {
  clear: () => cache.clear(),
  invalidate: (pattern) => apiWithCache.invalidateCache(pattern),
  getStats: () => ({
    size: cache.cache.size,
    maxSize: cache.maxSize
  })
};

export default apiWithCache;
