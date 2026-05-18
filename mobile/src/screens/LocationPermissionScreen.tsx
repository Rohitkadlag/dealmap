import React, { useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  ActivityIndicator,
  Linking,
  Platform,
  ScrollView,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { UserLocation } from '../types';
import {
  requestLocationPermission,
  getCurrentLocation,
} from '../utils/location';

interface LocationPermissionScreenProps {
  onPermissionGranted: (location: UserLocation) => void;
}

type PermissionState = 'idle' | 'requesting' | 'denied' | 'error';

const LocationPermissionScreen: React.FC<LocationPermissionScreenProps> = ({
  onPermissionGranted,
}) => {
  const [state, setState] = useState<PermissionState>('idle');
  const [errorMessage, setErrorMessage] = useState<string>('');

  const handleAllowLocation = async () => {
    setState('requesting');
    setErrorMessage('');

    try {
      const granted = await requestLocationPermission();

      if (!granted) {
        setState('denied');
        return;
      }

      const location = await getCurrentLocation();
      onPermissionGranted(location);
    } catch (err) {
      const message =
        err instanceof Error ? err.message : 'Failed to get location';
      setErrorMessage(message);
      setState('error');
    }
  };

  const handleOpenSettings = async () => {
    if (Platform.OS === 'ios') {
      await Linking.openURL('app-settings:');
    } else {
      await Linking.openSettings();
    }
  };

  const features = [
    { icon: '🧡', platform: 'Swiggy Dineout', description: 'Dineout offers' },
    { icon: '❤️', platform: 'Zomato Dining', description: 'Gold dining deals' },
    { icon: '💚', platform: 'EazyDiner', description: 'Prime discounts' },
  ];

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}>
        {/* Hero Section */}
        <View style={styles.heroSection}>
          <View style={styles.iconContainer}>
            <Text style={styles.heroIcon}>🍽️</Text>
            <View style={styles.pinContainer}>
              <Text style={styles.pinIcon}>📍</Text>
            </View>
          </View>

          <Text style={styles.title}>Find Dining Deals{'\n'}Near You</Text>
          <Text style={styles.subtitle}>
            We'll show you the best dine-in discounts at restaurants nearby —
            comparing Swiggy, Zomato, and EazyDiner side by side.
          </Text>
        </View>

        {/* Features */}
        <View style={styles.featuresContainer}>
          <Text style={styles.featuresTitle}>Platforms we compare</Text>
          {features.map(feature => (
            <View key={feature.platform} style={styles.featureRow}>
              <Text style={styles.featureIcon}>{feature.icon}</Text>
              <View style={styles.featureTextContainer}>
                <Text style={styles.featurePlatform}>{feature.platform}</Text>
                <Text style={styles.featureDescription}>
                  {feature.description}
                </Text>
              </View>
              <Text style={styles.checkmark}>✓</Text>
            </View>
          ))}
        </View>

        {/* CTA */}
        <View style={styles.ctaContainer}>
          {state === 'idle' || state === 'error' ? (
            <TouchableOpacity
              style={styles.ctaButton}
              onPress={handleAllowLocation}
              activeOpacity={0.85}>
              <Text style={styles.ctaButtonText}>📍 Allow Location Access</Text>
            </TouchableOpacity>
          ) : state === 'requesting' ? (
            <View style={styles.loadingContainer}>
              <ActivityIndicator color="#FFFFFF" size="small" />
              <Text style={styles.loadingText}>Getting your location...</Text>
            </View>
          ) : null}

          {state === 'denied' && (
            <View style={styles.deniedContainer}>
              <Text style={styles.deniedTitle}>📍 Location Required</Text>
              <Text style={styles.deniedText}>
                DineDiscount needs location access to find restaurants near you.
                Please enable it in your device settings.
              </Text>
              <TouchableOpacity
                style={styles.settingsButton}
                onPress={handleOpenSettings}
                activeOpacity={0.8}>
                <Text style={styles.settingsButtonText}>Open Settings</Text>
              </TouchableOpacity>
              <TouchableOpacity
                style={styles.retryLink}
                onPress={handleAllowLocation}>
                <Text style={styles.retryLinkText}>Try Again</Text>
              </TouchableOpacity>
            </View>
          )}

          {state === 'error' && errorMessage.length > 0 && (
            <Text style={styles.errorText}>{errorMessage}</Text>
          )}
        </View>

        {/* Privacy note */}
        <Text style={styles.privacyNote}>
          🔒 Your location is only used to find nearby restaurants and is never
          stored on our servers.
        </Text>
      </ScrollView>
    </SafeAreaView>
  );
};

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: '#FFFFFF',
  },
  scrollContent: {
    flexGrow: 1,
    paddingHorizontal: 28,
    paddingTop: 40,
    paddingBottom: 40,
  },
  heroSection: {
    alignItems: 'center',
    marginBottom: 40,
  },
  iconContainer: {
    position: 'relative',
    width: 120,
    height: 120,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 28,
  },
  heroIcon: {
    fontSize: 80,
  },
  pinContainer: {
    position: 'absolute',
    bottom: -4,
    right: -4,
    backgroundColor: '#FFFFFF',
    borderRadius: 20,
    padding: 2,
  },
  pinIcon: {
    fontSize: 32,
  },
  title: {
    fontSize: 30,
    fontWeight: '800',
    color: '#1A1A2E',
    textAlign: 'center',
    lineHeight: 38,
    marginBottom: 16,
  },
  subtitle: {
    fontSize: 15,
    color: '#666666',
    textAlign: 'center',
    lineHeight: 24,
  },
  featuresContainer: {
    backgroundColor: '#F5FBF8',
    borderRadius: 16,
    padding: 20,
    marginBottom: 36,
    borderWidth: 1,
    borderColor: '#C8E6C9',
  },
  featuresTitle: {
    fontSize: 13,
    fontWeight: '600',
    color: '#1A6B4A',
    textTransform: 'uppercase',
    letterSpacing: 1,
    marginBottom: 16,
  },
  featureRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 14,
  },
  featureIcon: {
    fontSize: 24,
    marginRight: 14,
  },
  featureTextContainer: {
    flex: 1,
  },
  featurePlatform: {
    fontSize: 15,
    fontWeight: '700',
    color: '#1A1A2E',
  },
  featureDescription: {
    fontSize: 12,
    color: '#888888',
    marginTop: 1,
  },
  checkmark: {
    fontSize: 18,
    color: '#1A6B4A',
    fontWeight: '700',
  },
  ctaContainer: {
    marginBottom: 20,
  },
  ctaButton: {
    backgroundColor: '#1A6B4A',
    borderRadius: 16,
    paddingVertical: 18,
    alignItems: 'center',
    shadowColor: '#1A6B4A',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.3,
    shadowRadius: 8,
    elevation: 6,
  },
  ctaButtonText: {
    color: '#FFFFFF',
    fontSize: 17,
    fontWeight: '800',
    letterSpacing: 0.3,
  },
  loadingContainer: {
    backgroundColor: '#1A6B4A',
    borderRadius: 16,
    paddingVertical: 18,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 12,
  },
  loadingText: {
    color: '#FFFFFF',
    fontSize: 16,
    fontWeight: '600',
    marginLeft: 12,
  },
  deniedContainer: {
    backgroundColor: '#FFF3E0',
    borderRadius: 16,
    padding: 20,
    alignItems: 'center',
    borderWidth: 1,
    borderColor: '#FFE0B2',
  },
  deniedTitle: {
    fontSize: 18,
    fontWeight: '700',
    color: '#E65100',
    marginBottom: 10,
  },
  deniedText: {
    fontSize: 14,
    color: '#666666',
    textAlign: 'center',
    lineHeight: 22,
    marginBottom: 20,
  },
  settingsButton: {
    backgroundColor: '#E65100',
    borderRadius: 12,
    paddingVertical: 12,
    paddingHorizontal: 28,
    marginBottom: 12,
  },
  settingsButtonText: {
    color: '#FFFFFF',
    fontSize: 15,
    fontWeight: '700',
  },
  retryLink: {
    padding: 8,
  },
  retryLinkText: {
    color: '#1A6B4A',
    fontSize: 14,
    fontWeight: '600',
    textDecorationLine: 'underline',
  },
  errorText: {
    color: '#D32F2F',
    fontSize: 13,
    textAlign: 'center',
    marginTop: 12,
    lineHeight: 20,
  },
  privacyNote: {
    fontSize: 12,
    color: '#AAAAAA',
    textAlign: 'center',
    lineHeight: 18,
  },
});

export default LocationPermissionScreen;
