import axios from 'axios';
import AsyncStorage from '@react-native-async-storage/async-storage';
import Constants from 'expo-constants';

const API_URL = process.env.EXPO_PUBLIC_BACKEND_URL || 'http://localhost:8001';

const api = axios.create({
  baseURL: `${API_URL}/api`,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add token to requests
api.interceptors.request.use(
  async (config) => {
    const token = await AsyncStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Handle auth errors
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      await AsyncStorage.removeItem('token');
      await AsyncStorage.removeItem('user');
    }
    return Promise.reject(error);
  }
);

export interface User {
  id: string;
  email: string;
  name: string;
  currentLevel: number;
  totalXp: number;
  avatarId?: string;
  currentHp: number;
  maxHp: number;
}

export interface Subject {
  id: string;
  name: string;
  description: string;
}

export interface Question {
  id: string;
  subjectId: string;
  text: string;
  choices: string[];
  damagePoints: number;
}

export interface AnswerResponse {
  correct: boolean;
  correctAnswerIndex: number;
  damage: number;
}

export interface LeaderboardEntry {
  name: string;
  totalXp: number;
  currentLevel: number;
  avatarId?: string;
}

// Auth APIs
export const authAPI = {
  register: async (email: string, password: string, name: string, avatar?: string) => {
    const response = await api.post('/register', { email, password, name, avatar });
    return response.data;
  },
  login: async (email: string, password: string) => {
    const response = await api.post('/login', { email, password });
    return response.data;
  },
  getMe: async () => {
    const response = await api.get('/me');
    return response.data;
  },
  updateProfile: async (data: { name?: string; avatar?: string }) => {
    const response = await api.put('/profile', data);
    return response.data;
  },
};

// Game APIs
export const gameAPI = {
  getSubjects: async (): Promise<Subject[]> => {
    const response = await api.get('/subjects');
    return response.data;
  },
  startBattle: async (subjectId: string): Promise<Question[]> => {
    const response = await api.post('/battle/start', { subjectId });
    return response.data;
  },
  checkAnswer: async (questionId: string, selectedIndex: number): Promise<AnswerResponse> => {
    const response = await api.post('/battle/answer', { questionId, selectedIndex });
    return response.data;
  },
  endBattle: async (userId: string, xpEarned: number, isWin: boolean): Promise<User> => {
    const response = await api.post('/battle/end', { userId, xpEarned, isWin });
    return response.data;
  },
  updateHp: async (currentHp: number) => {
    const response = await api.post('/battle/update-hp', { currentHp });
    return response.data;
  },
  getLeaderboard: async (): Promise<LeaderboardEntry[]> => {
    const response = await api.get('/leaderboard');
    return response.data;
  },
};

export default api;
