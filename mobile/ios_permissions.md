# iOS Info.plist Permissions Required

After running `npx react-native init DineDiscount`, open `ios/DineDiscount/Info.plist` and add the following keys inside the root `<dict>` element:

```xml
<!-- Location permission — required for finding nearby restaurants -->
<key>NSLocationWhenInUseUsageDescription</key>
<string>DineDiscount uses your location to find nearby restaurants with the best dining discounts from Swiggy Dineout, Zomato Dining, and EazyDiner.</string>

<key>NSLocationAlwaysAndWhenInUseUsageDescription</key>
<string>DineDiscount uses your location to find nearby restaurants with the best dining discounts from Swiggy Dineout, Zomato Dining, and EazyDiner.</string>
```

## Where to add in Info.plist

The file looks like this — add the keys anywhere inside the top-level `<dict>`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" ...>
<plist version="1.0">
<dict>
    <!-- ... existing keys ... -->

    <!-- ADD THESE: -->
    <key>NSLocationWhenInUseUsageDescription</key>
    <string>DineDiscount uses your location to find nearby restaurants with the best dining discounts from Swiggy Dineout, Zomato Dining, and EazyDiner.</string>

    <key>NSLocationAlwaysAndWhenInUseUsageDescription</key>
    <string>DineDiscount uses your location to find nearby restaurants with the best dining discounts from Swiggy Dineout, Zomato Dining, and EazyDiner.</string>

</dict>
</plist>
```

## Additional setup notes

### react-native-permissions (iOS)
In `ios/Podfile`, add the permission pod:
```ruby
permissions_path = '../node_modules/react-native-permissions/ios'
pod 'Permission-LocationWhenInUse', :path => "#{permissions_path}/LocationWhenInUse"
```

### @gorhom/bottom-sheet
Requires `react-native-reanimated` and `react-native-gesture-handler` to be set up.
In `ios/DineDiscount/AppDelegate.mm`, ensure `[ReanimatedModule moduleForName:]` is present (handled automatically by the babel plugin).

### react-native-vector-icons (iOS)
In `ios/Podfile` ensure fonts are linked:
```ruby
pod 'RNVectorIcons', :path => '../node_modules/react-native-vector-icons'
```
Or add to `Info.plist`:
```xml
<key>UIAppFonts</key>
<array>
    <string>MaterialIcons.ttf</string>
    <string>Ionicons.ttf</string>
</array>
```

### Android permissions
In `android/app/src/main/AndroidManifest.xml`, add:
```xml
<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />
<uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />
```
