import React, {
  useState,
  useEffect,
  useCallback,
  useRef,
} from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  TextInput,
  TouchableOpacity,
  ScrollView,
  RefreshControl,
  ActivityIndicator,
  ListRenderItem,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { NativeStackScreenProps } from '@react-navigation/native-stack';
import { RootStackParamList } from '../navigation/AppNavigator';
import { RestaurantNearbyItem, AreaFilter } from '../types';
import ApiService from '../services/api';
import RestaurantCard from '../components/RestaurantCard';
import LoadingCard from '../components/LoadingCard';
import EmptyState from '../components/EmptyState';
import ErrorState from '../components/ErrorState';
import FilterBottomSheet from '../components/FilterBottomSheet';

type Props = NativeStackScreenProps<RootStackParamList, 'NearbyRestaurants'>;

const NearbyRestaurantsScreen: React.FC<Props> = ({ navigation, route }) => {
  const { location } = route.params;

  const [restaurants, setRestaurants] = useState<RestaurantNearbyItem[]>([]);
  const [areas, setAreas] = useState<AreaFilter[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedLocality, setSelectedLocality] = useState<string | null>(null);
  const [showFilters, setShowFilters] = useState(false);
  const [totalCount, setTotalCount] = useState(0);

  const searchTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const fetchRestaurants = useCallback(
    async (locality?: string | null, refresh = false) => {
      if (!refresh) {
        setLoading(true);
      }
      setError(null);

      try {
        const response = await ApiService.getNearbyRestaurants(
          location.latitude,
          location.longitude,
          15,
          locality ?? undefined,
          1,
          50,
        );
        setRestaurants(response.restaurants);
        setTotalCount(response.total);
      } catch (err) {
        const message =
          err instanceof Error ? err.message : 'Failed to load restaurants';
        setError(message);
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [location],
  );

  const fetchAreas = useCallback(async () => {
    try {
      const areaList = await ApiService.getAreas(
        location.latitude,
        location.longitude,
        15,
      );
      setAreas(areaList);
    } catch {
      // Areas are non-critical, silently fail
    }
  }, [location]);

  useEffect(() => {
    fetchRestaurants(selectedLocality);
    fetchAreas();
  }, [fetchRestaurants, fetchAreas, selectedLocality]);

  const handleSearch = useCallback(
    (query: string) => {
      setSearchQuery(query);
      if (searchTimer.current) {
        clearTimeout(searchTimer.current);
      }
      if (query.trim().length === 0) {
        fetchRestaurants(selectedLocality);
        return;
      }
      searchTimer.current = setTimeout(async () => {
        setLoading(true);
        setError(null);
        try {
          const results = await ApiService.searchRestaurants(
            query,
            location.latitude,
            location.longitude,
          );
          setRestaurants(results);
          setTotalCount(results.length);
        } catch (err) {
          const message =
            err instanceof Error ? err.message : 'Search failed';
          setError(message);
        } finally {
          setLoading(false);
        }
      }, 400);
    },
    [selectedLocality, fetchRestaurants, location],
  );

  const handleLocalitySelect = useCallback(
    (locality: string | null) => {
      setSelectedLocality(locality);
      setSearchQuery('');
    },
    [],
  );

  const handleRefresh = useCallback(() => {
    setRefreshing(true);
    fetchRestaurants(selectedLocality, true);
    fetchAreas();
  }, [fetchRestaurants, fetchAreas, selectedLocality]);

  const handleCardPress = useCallback(
    (restaurant: RestaurantNearbyItem) => {
      navigation.navigate('RestaurantDetail', {
        restaurantId: restaurant.id,
        restaurantName: restaurant.name,
      });
    },
    [navigation],
  );

  const renderRestaurantCard: ListRenderItem<RestaurantNearbyItem> =
    useCallback(
      ({ item }) => (
        <RestaurantCard
          restaurant={item}
          onPress={() => handleCardPress(item)}
        />
      ),
      [handleCardPress],
    );

  const keyExtractor = useCallback(
    (item: RestaurantNearbyItem) => item.id,
    [],
  );

  const renderLoading = () => (
    <View>
      {[1, 2, 3, 4, 5].map(i => (
        <LoadingCard key={i} />
      ))}
    </View>
  );

  const renderContent = () => {
    if (loading && !refreshing) {
      return renderLoading();
    }

    if (error !== null) {
      return (
        <ErrorState message={error} onRetry={() => fetchRestaurants(selectedLocality)} />
      );
    }

    if (restaurants.length === 0) {
      return (
        <EmptyState
          title="No Restaurants Found"
          subtitle={
            selectedLocality !== null
              ? `No restaurants with dining offers found in ${selectedLocality}. Try a different area.`
              : 'No restaurants with dining offers found nearby. Try expanding your search.'
          }
          actionLabel={selectedLocality !== null ? 'Clear Filter' : undefined}
          onAction={
            selectedLocality !== null
              ? () => handleLocalitySelect(null)
              : undefined
          }
        />
      );
    }

    return (
      <FlatList
        data={restaurants}
        renderItem={renderRestaurantCard}
        keyExtractor={keyExtractor}
        contentContainerStyle={styles.listContent}
        showsVerticalScrollIndicator={false}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={handleRefresh}
            tintColor="#1A6B4A"
            colors={['#1A6B4A']}
          />
        }
      />
    );
  };

  const currentAreaLabel =
    selectedLocality !== null ? selectedLocality : 'Nearby';

  return (
    <SafeAreaView style={styles.safeArea} edges={['top']}>
      {/* Header */}
      <View style={styles.header}>
        <View style={styles.headerTop}>
          <View>
            <Text style={styles.appName}>DineDiscount</Text>
            <Text style={styles.appTagline}>Best dining deals near you</Text>
          </View>
          <View style={styles.locationInfo}>
            <Text style={styles.locationIcon}>📍</Text>
            <Text style={styles.locationText} numberOfLines={1}>
              {currentAreaLabel}
            </Text>
          </View>
        </View>

        {/* Search bar */}
        <View style={styles.searchBar}>
          <Text style={styles.searchIcon}>🔍</Text>
          <TextInput
            style={styles.searchInput}
            placeholder="Search restaurants..."
            placeholderTextColor="#999999"
            value={searchQuery}
            onChangeText={handleSearch}
            returnKeyType="search"
            clearButtonMode="while-editing"
            autoCorrect={false}
          />
          {searchQuery.length > 0 && (
            <TouchableOpacity onPress={() => handleSearch('')}>
              <Text style={styles.clearText}>✕</Text>
            </TouchableOpacity>
          )}
        </View>

        {/* Filter chips */}
        <View style={styles.filterRow}>
          <ScrollView
            horizontal
            showsHorizontalScrollIndicator={false}
            contentContainerStyle={styles.filterChipsContent}>
            <TouchableOpacity
              style={[
                styles.filterChip,
                selectedLocality === null && styles.activeFilterChip,
              ]}
              onPress={() => handleLocalitySelect(null)}>
              <Text
                style={[
                  styles.filterChipText,
                  selectedLocality === null && styles.activeFilterChipText,
                ]}>
                All Areas
              </Text>
            </TouchableOpacity>
            {areas.slice(0, 8).map(area => (
              <TouchableOpacity
                key={area.locality}
                style={[
                  styles.filterChip,
                  selectedLocality === area.locality && styles.activeFilterChip,
                ]}
                onPress={() => handleLocalitySelect(area.locality)}>
                <Text
                  style={[
                    styles.filterChipText,
                    selectedLocality === area.locality &&
                      styles.activeFilterChipText,
                  ]}>
                  {area.locality}
                </Text>
              </TouchableOpacity>
            ))}
          </ScrollView>

          <TouchableOpacity
            style={styles.filterButton}
            onPress={() => setShowFilters(true)}>
            <Text style={styles.filterButtonText}>⚙️</Text>
          </TouchableOpacity>
        </View>

        {/* Count */}
        {!loading && error === null && (
          <Text style={styles.countText}>
            {totalCount} restaurant{totalCount !== 1 ? 's' : ''} nearby
          </Text>
        )}
        {loading && !refreshing && (
          <View style={styles.loadingRow}>
            <ActivityIndicator size="small" color="#1A6B4A" />
            <Text style={styles.loadingText}>Finding restaurants...</Text>
          </View>
        )}
      </View>

      {/* Content */}
      <View style={styles.content}>{renderContent()}</View>

      {/* Filter Bottom Sheet */}
      {showFilters && (
        <FilterBottomSheet
          areas={areas}
          selectedLocality={selectedLocality}
          onSelect={handleLocalitySelect}
          onClose={() => setShowFilters(false)}
        />
      )}
    </SafeAreaView>
  );
};

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: '#F5F5F5',
  },
  header: {
    backgroundColor: '#FFFFFF',
    paddingHorizontal: 16,
    paddingTop: 12,
    paddingBottom: 8,
    shadowColor: '#000000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.06,
    shadowRadius: 8,
    elevation: 4,
    zIndex: 10,
  },
  headerTop: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 12,
  },
  appName: {
    fontSize: 22,
    fontWeight: '900',
    color: '#1A6B4A',
    letterSpacing: -0.5,
  },
  appTagline: {
    fontSize: 11,
    color: '#999999',
    marginTop: 1,
  },
  locationInfo: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#E8F5E9',
    borderRadius: 12,
    paddingHorizontal: 10,
    paddingVertical: 6,
    maxWidth: 140,
  },
  locationIcon: {
    fontSize: 12,
    marginRight: 4,
  },
  locationText: {
    fontSize: 12,
    color: '#1A6B4A',
    fontWeight: '600',
    flex: 1,
  },
  searchBar: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#F5F5F5',
    borderRadius: 12,
    paddingHorizontal: 12,
    paddingVertical: 10,
    marginBottom: 10,
  },
  searchIcon: {
    fontSize: 14,
    marginRight: 8,
  },
  searchInput: {
    flex: 1,
    fontSize: 14,
    color: '#1A1A2E',
    padding: 0,
  },
  clearText: {
    fontSize: 14,
    color: '#999999',
    padding: 4,
  },
  filterRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 8,
  },
  filterChipsContent: {
    alignItems: 'center',
    paddingRight: 8,
  },
  filterChip: {
    backgroundColor: '#F0F0F0',
    borderRadius: 20,
    paddingHorizontal: 14,
    paddingVertical: 6,
    marginRight: 8,
    borderWidth: 1,
    borderColor: 'transparent',
  },
  activeFilterChip: {
    backgroundColor: '#E8F5E9',
    borderColor: '#1A6B4A',
  },
  filterChipText: {
    fontSize: 12,
    color: '#666666',
    fontWeight: '500',
  },
  activeFilterChipText: {
    color: '#1A6B4A',
    fontWeight: '700',
  },
  filterButton: {
    padding: 6,
    marginLeft: 4,
  },
  filterButtonText: {
    fontSize: 20,
  },
  countText: {
    fontSize: 12,
    color: '#999999',
    marginBottom: 4,
  },
  loadingRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 4,
  },
  loadingText: {
    fontSize: 12,
    color: '#999999',
    marginLeft: 8,
  },
  content: {
    flex: 1,
  },
  listContent: {
    paddingTop: 8,
    paddingBottom: 24,
  },
});

export default NearbyRestaurantsScreen;
