import React, { useState, useCallback } from 'react';
import { NavigationContainer } from '@react-navigation/native';
import {
  createNativeStackNavigator,
  NativeStackNavigationOptions,
} from '@react-navigation/native-stack';
import { UserLocation } from '../types';
import LocationPermissionScreen from '../screens/LocationPermissionScreen';
import NearbyRestaurantsScreen from '../screens/NearbyRestaurantsScreen';
import RestaurantDetailScreen from '../screens/RestaurantDetailScreen';

export type RootStackParamList = {
  LocationPermission: undefined;
  NearbyRestaurants: { location: UserLocation };
  RestaurantDetail: {
    restaurantId: string;
    restaurantName: string;
  };
};

const Stack = createNativeStackNavigator<RootStackParamList>();

const defaultScreenOptions: NativeStackNavigationOptions = {
  headerShown: false,
  animation: 'slide_from_right',
  contentStyle: { backgroundColor: '#F5F5F5' },
};

const AppNavigator: React.FC = () => {
  const [userLocation, setUserLocation] = useState<UserLocation | null>(null);

  const handlePermissionGranted = useCallback((location: UserLocation) => {
    setUserLocation(location);
  }, []);

  return (
    <NavigationContainer>
      <Stack.Navigator screenOptions={defaultScreenOptions}>
        {userLocation === null ? (
          <Stack.Screen name="LocationPermission">
            {() => (
              <LocationPermissionScreen
                onPermissionGranted={handlePermissionGranted}
              />
            )}
          </Stack.Screen>
        ) : (
          <>
            <Stack.Screen
              name="NearbyRestaurants"
              component={NearbyRestaurantsScreen}
              initialParams={{ location: userLocation }}
            />
            <Stack.Screen
              name="RestaurantDetail"
              component={RestaurantDetailScreen}
            />
          </>
        )}
      </Stack.Navigator>
    </NavigationContainer>
  );
};

export default AppNavigator;
