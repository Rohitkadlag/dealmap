import axios from 'axios';
import {
  NearbyRestaurantsResponse,
  RestaurantDetail,
  RestaurantNearbyItem,
  AreaFilter,
  Platform,
} from '../types';

// iOS Simulator: 127.0.0.1 routes to the Mac's localhost
const BASE_URL = 'http://127.0.0.1:8000';

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' },
});

api.interceptors.response.use(
  response => response,
  error => {
    if (error.response) {
      const message =
        error.response.data?.detail ||
        error.response.data?.message ||
        `Server error: ${error.response.status}`;
      return Promise.reject(new Error(message));
    } else if (error.request) {
      return Promise.reject(
        new Error('Network error. Is the backend running on port 8000?'),
      );
    }
    return Promise.reject(error);
  },
);

export const ApiService = {
  getNearbyRestaurants: async (
    lat: number,
    lng: number,
    radiusKm: number = 15,
    locality?: string,
    page: number = 1,
    limit: number = 50,
  ): Promise<NearbyRestaurantsResponse> => {
    const params: Record<string, string | number> = {
      lat,
      lng,
      radius_km: radiusKm,
      page,
      limit,
    };
    if (locality) {
      params.locality = locality;
    }
    const response = await api.get<NearbyRestaurantsResponse>(
      '/restaurants/nearby',
      { params },
    );
    return response.data;
  },

  getRestaurantDetail: async (id: string): Promise<RestaurantDetail> => {
    const response = await api.get<RestaurantDetail>(`/restaurants/${id}`);
    return response.data;
  },

  searchRestaurants: async (
    query: string,
    lat?: number,
    lng?: number,
  ): Promise<RestaurantNearbyItem[]> => {
    const params: Record<string, string | number> = { query };
    if (lat !== undefined) { params.lat = lat; }
    if (lng !== undefined) { params.lng = lng; }
    const response = await api.get<RestaurantNearbyItem[]>(
      '/restaurants/search',
      { params },
    );
    return response.data;
  },

  getAreas: async (
    lat?: number,
    lng?: number,
    radiusKm?: number,
  ): Promise<AreaFilter[]> => {
    const params: Record<string, string | number> = {};
    if (lat !== undefined) { params.lat = lat; }
    if (lng !== undefined) { params.lng = lng; }
    if (radiusKm !== undefined) { params.radius_km = radiusKm; }
    const response = await api.get<AreaFilter[]>('/filters/areas', { params });
    return response.data;
  },

  getPlatforms: async (): Promise<Platform[]> => {
    const response = await api.get<Platform[]>('/offers/platforms');
    return response.data;
  },

  seedData: async (): Promise<{ message: string; count: number }> => {
    const response = await api.post('/admin/seed');
    return response.data;
  },
};

export default ApiService;
