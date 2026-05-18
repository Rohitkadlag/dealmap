import React, { useEffect, useRef } from 'react';
import { View, StyleSheet, Animated } from 'react-native';

const LoadingCard: React.FC = () => {
  const shimmerAnim = useRef(new Animated.Value(0)).current;

  useEffect(() => {
    const shimmerAnimation = Animated.loop(
      Animated.sequence([
        Animated.timing(shimmerAnim, {
          toValue: 1,
          duration: 900,
          useNativeDriver: true,
        }),
        Animated.timing(shimmerAnim, {
          toValue: 0,
          duration: 900,
          useNativeDriver: true,
        }),
      ]),
    );
    shimmerAnimation.start();
    return () => shimmerAnimation.stop();
  }, [shimmerAnim]);

  const opacity = shimmerAnim.interpolate({
    inputRange: [0, 1],
    outputRange: [0.3, 0.7],
  });

  const ShimmerBlock: React.FC<{
    width: number | string;
    height: number;
    borderRadius?: number;
    marginBottom?: number;
    marginTop?: number;
  }> = ({ width, height, borderRadius = 6, marginBottom = 0, marginTop = 0 }) => (
    <Animated.View
      style={[
        styles.shimmerBlock,
        {
          width: width as number,
          height,
          borderRadius,
          opacity,
          marginBottom,
          marginTop,
        },
      ]}
    />
  );

  return (
    <View style={styles.card}>
      {/* Top row: name + distance */}
      <View style={styles.topRow}>
        <ShimmerBlock width="60%" height={18} borderRadius={6} />
        <ShimmerBlock width={60} height={22} borderRadius={11} />
      </View>

      {/* Meta row */}
      <View style={styles.metaRow}>
        <ShimmerBlock width={80} height={12} marginTop={8} />
        <View style={styles.spacer} />
        <ShimmerBlock width={60} height={12} marginTop={8} />
        <View style={styles.spacer} />
        <ShimmerBlock width={50} height={12} marginTop={8} />
      </View>

      {/* Best deal banner */}
      <ShimmerBlock width="100%" height={36} borderRadius={8} marginTop={10} marginBottom={10} />

      {/* Platform badges */}
      <View style={styles.badgesRow}>
        <ShimmerBlock width={90} height={44} borderRadius={20} />
        <View style={{ width: 8 }} />
        <ShimmerBlock width={90} height={44} borderRadius={20} />
        <View style={{ width: 8 }} />
        <ShimmerBlock width={90} height={44} borderRadius={20} />
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  card: {
    backgroundColor: '#FFFFFF',
    borderRadius: 12,
    padding: 16,
    marginHorizontal: 16,
    marginVertical: 6,
    shadowColor: '#000000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.06,
    shadowRadius: 8,
    elevation: 2,
  },
  topRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  metaRow: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  badgesRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginTop: 4,
  },
  shimmerBlock: {
    backgroundColor: '#E0E0E0',
  },
  spacer: {
    width: 12,
  },
});

export default LoadingCard;
