import React, { useCallback, useMemo, useRef, useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  TextInput,
  FlatList,
} from 'react-native';
import BottomSheet, {
  BottomSheetView,
  BottomSheetBackdrop,
  BottomSheetFlatList,
} from '@gorhom/bottom-sheet';
import { AreaFilter } from '../types';

interface FilterBottomSheetProps {
  areas: AreaFilter[];
  selectedLocality: string | null;
  onSelect: (locality: string | null) => void;
  onClose: () => void;
}

const FilterBottomSheet: React.FC<FilterBottomSheetProps> = ({
  areas,
  selectedLocality,
  onSelect,
  onClose,
}) => {
  const bottomSheetRef = useRef<BottomSheet>(null);
  const snapPoints = useMemo(() => ['50%', '85%'], []);
  const [searchQuery, setSearchQuery] = useState('');

  const filteredAreas = useMemo(() => {
    if (!searchQuery.trim()) {
      return areas;
    }
    return areas.filter(area =>
      area.locality.toLowerCase().includes(searchQuery.toLowerCase()),
    );
  }, [areas, searchQuery]);

  const renderBackdrop = useCallback(
    (props: Parameters<typeof BottomSheetBackdrop>[0]) => (
      <BottomSheetBackdrop
        {...props}
        disappearsOnIndex={-1}
        appearsOnIndex={0}
        onPress={onClose}
      />
    ),
    [onClose],
  );

  const handleSelect = useCallback(
    (locality: string | null) => {
      onSelect(locality);
      onClose();
    },
    [onSelect, onClose],
  );

  interface AreaListItem {
    type: 'all' | 'area';
    area?: AreaFilter;
  }

  const listData: AreaListItem[] = useMemo(() => {
    const items: AreaListItem[] = [];
    if (!searchQuery.trim()) {
      items.push({ type: 'all' });
    }
    filteredAreas.forEach(area => items.push({ type: 'area', area }));
    return items;
  }, [filteredAreas, searchQuery]);

  const renderItem = useCallback(
    ({ item }: { item: AreaListItem }) => {
      if (item.type === 'all') {
        const isSelected = selectedLocality === null;
        return (
          <TouchableOpacity
            style={[styles.areaItem, isSelected && styles.selectedItem]}
            onPress={() => handleSelect(null)}>
            <View style={styles.areaInfo}>
              <Text
                style={[
                  styles.areaName,
                  isSelected && styles.selectedAreaName,
                ]}>
                All Areas
              </Text>
              <Text style={styles.areaCount}>{areas.length} localities</Text>
            </View>
            {isSelected && <Text style={styles.checkmark}>✓</Text>}
          </TouchableOpacity>
        );
      }

      const area = item.area!;
      const isSelected = selectedLocality === area.locality;
      return (
        <TouchableOpacity
          style={[styles.areaItem, isSelected && styles.selectedItem]}
          onPress={() => handleSelect(area.locality)}>
          <View style={styles.areaInfo}>
            <Text
              style={[styles.areaName, isSelected && styles.selectedAreaName]}>
              {area.locality}
            </Text>
            <Text style={styles.areaCount}>
              {area.count} restaurant{area.count !== 1 ? 's' : ''}
            </Text>
          </View>
          {isSelected && <Text style={styles.checkmark}>✓</Text>}
        </TouchableOpacity>
      );
    },
    [selectedLocality, handleSelect, areas.length],
  );

  return (
    <BottomSheet
      ref={bottomSheetRef}
      index={0}
      snapPoints={snapPoints}
      backdropComponent={renderBackdrop}
      enablePanDownToClose
      onClose={onClose}
      handleIndicatorStyle={styles.handle}>
      <BottomSheetView style={styles.header}>
        <Text style={styles.title}>Filter by Area</Text>
        <TouchableOpacity onPress={onClose} style={styles.closeButton}>
          <Text style={styles.closeText}>✕</Text>
        </TouchableOpacity>
      </BottomSheetView>

      <BottomSheetView style={styles.searchContainer}>
        <Text style={styles.searchIcon}>🔍</Text>
        <TextInput
          style={styles.searchInput}
          placeholder="Search areas..."
          placeholderTextColor="#999999"
          value={searchQuery}
          onChangeText={setSearchQuery}
          clearButtonMode="while-editing"
          autoCorrect={false}
        />
      </BottomSheetView>

      <BottomSheetFlatList
        data={listData}
        keyExtractor={(item, index) =>
          item.type === 'all' ? 'all' : item.area?.locality ?? String(index)
        }
        renderItem={renderItem}
        contentContainerStyle={styles.listContent}
        showsVerticalScrollIndicator={false}
      />
    </BottomSheet>
  );
};

const styles = StyleSheet.create({
  handle: {
    backgroundColor: '#CCCCCC',
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 20,
    paddingVertical: 12,
    borderBottomWidth: 1,
    borderBottomColor: '#F0F0F0',
  },
  title: {
    fontSize: 18,
    fontWeight: '700',
    color: '#1A1A2E',
  },
  closeButton: {
    padding: 4,
  },
  closeText: {
    fontSize: 18,
    color: '#666666',
  },
  searchContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    marginHorizontal: 16,
    marginVertical: 12,
    backgroundColor: '#F5F5F5',
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 8,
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
  listContent: {
    paddingBottom: 40,
  },
  areaItem: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingVertical: 14,
    borderBottomWidth: 1,
    borderBottomColor: '#F5F5F5',
  },
  selectedItem: {
    backgroundColor: '#E8F5E9',
  },
  areaInfo: {
    flex: 1,
  },
  areaName: {
    fontSize: 15,
    fontWeight: '500',
    color: '#1A1A2E',
  },
  selectedAreaName: {
    color: '#1A6B4A',
    fontWeight: '700',
  },
  areaCount: {
    fontSize: 12,
    color: '#999999',
    marginTop: 2,
  },
  checkmark: {
    fontSize: 18,
    color: '#1A6B4A',
    fontWeight: '700',
  },
});

export default FilterBottomSheet;
