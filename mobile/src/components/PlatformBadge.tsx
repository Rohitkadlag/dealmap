import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { getPlatformColor, getPlatformDisplayName } from '../utils/discount';

interface PlatformBadgeProps {
  slug: string;
  discountText: string;
  isHighlighted?: boolean;
}

const PlatformBadge: React.FC<PlatformBadgeProps> = ({
  slug,
  discountText,
  isHighlighted = false,
}) => {
  const color = getPlatformColor(slug);
  const displayName = getPlatformDisplayName(slug);

  return (
    <View
      style={[
        styles.container,
        { backgroundColor: color + '26', borderColor: color },
        isHighlighted && styles.highlighted,
      ]}>
      {isHighlighted && (
        <View style={styles.bestTag}>
          <Text style={styles.bestTagText}>BEST</Text>
        </View>
      )}
      <Text style={[styles.platformName, { color }]} numberOfLines={1}>
        {displayName}
      </Text>
      <Text style={[styles.discountText, { color }]} numberOfLines={1}>
        {discountText}
      </Text>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    borderRadius: 20,
    borderWidth: 1,
    paddingHorizontal: 10,
    paddingVertical: 5,
    marginRight: 6,
    marginBottom: 4,
    minWidth: 80,
    alignItems: 'center',
    position: 'relative',
  },
  highlighted: {
    borderWidth: 2,
    borderColor: '#F5A623',
  },
  bestTag: {
    position: 'absolute',
    top: -8,
    right: -4,
    backgroundColor: '#F5A623',
    borderRadius: 6,
    paddingHorizontal: 4,
    paddingVertical: 1,
  },
  bestTagText: {
    color: '#FFFFFF',
    fontSize: 8,
    fontWeight: '800',
    letterSpacing: 0.5,
  },
  platformName: {
    fontSize: 10,
    fontWeight: '700',
    letterSpacing: 0.2,
  },
  discountText: {
    fontSize: 11,
    fontWeight: '600',
    marginTop: 1,
  },
});

export default PlatformBadge;
