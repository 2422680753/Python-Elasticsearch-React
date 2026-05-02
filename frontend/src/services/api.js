import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const resumeApi = {
  upload: (formData) => {
    return api.post('/upload-resume', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  },

  getAll: (page = 1, pageSize = 20) => {
    return api.get('/resumes', {
      params: {
        page: page,
        page_size: pageSize
      }
    });
  },

  getById: (id) => {
    return api.get(`/resumes/${id}`);
  },

  search: (params) => {
    return api.get('/search-candidates', { params });
  },
};

export const jobApi = {
  create: (jobData) => {
    return api.post('/jobs', jobData);
  },

  getAll: () => {
    return api.get('/jobs');
  },

  getById: (id) => {
    return api.get(`/jobs/${id}`);
  },

  matchCandidates: (jobId, topN = 10) => {
    return api.get(`/jobs/${jobId}/match-candidates`, {
      params: { top_n: topN },
    });
  },
};

export const interviewApi = {
  sendInvitation: (data) => {
    return api.post('/send-interview-invitation', data);
  },
};

export default api;
