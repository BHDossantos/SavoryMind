import { Tabs } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { C } from '../../constants/colors';

export default function RestaurantLayout() {
  const { t } = useTranslation();
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: C.restaurant.primary,
        tabBarInactiveTintColor: C.gray[400],
        tabBarStyle: { borderTopColor: C.gray[100], backgroundColor: '#fff' },
        tabBarLabelStyle: { fontSize: 11, fontWeight: '600' },
      }}
    >
      <Tabs.Screen name="dashboard"       options={{ title: t('nav.dashboard'), tabBarIcon: ({ color }) => <TabIcon icon="📊" color={color} /> }} />
      <Tabs.Screen name="menu"            options={{ title: t('nav.menu'),      tabBarIcon: ({ color }) => <TabIcon icon="🍽️" color={color} /> }} />
      <Tabs.Screen name="assistant"       options={{ title: t('nav.assistant'), tabBarIcon: ({ color }) => <TabIcon icon="👨‍🍳" color={color} /> }} />
      <Tabs.Screen name="sentiment"       options={{ title: t('nav.sentiment'), tabBarIcon: ({ color }) => <TabIcon icon="💬" color={color} /> }} />
      <Tabs.Screen name="more"            options={{ title: t('nav.more'),      tabBarIcon: ({ color }) => <TabIcon icon="⋯" color={color} /> }} />
      {/* Hidden from the tab bar — still reachable via direct route push. */}
      <Tabs.Screen name="recommendations" options={{ href: null }} />
      {/* Hidden from the tab bar — reachable from the More screen. */}
      <Tabs.Screen name="employees"       options={{ href: null }} />
      <Tabs.Screen name="coaching"        options={{ href: null }} />
      <Tabs.Screen name="inventory"       options={{ href: null }} />
      <Tabs.Screen name="billing"         options={{ href: null }} />
      <Tabs.Screen name="operations"      options={{ href: null }} />
      <Tabs.Screen name="integrations"    options={{ href: null }} />
      {/* AI-OS Digital Twin — reachable from the dashboard teaser card. */}
      <Tabs.Screen name="digital-twin"    options={{ href: null }} />
      {/* Live ordering + kitchen display — reachable from More / the dashboard. */}
      <Tabs.Screen name="take-order"      options={{ href: null }} />
      <Tabs.Screen name="kitchen-display" options={{ href: null }} />
      {/* Reached from More and the dashboard quick actions. Expo Router adds
          every undeclared file in this folder as an extra tab, which put 11
          raw route names ("crm", "stafftime", ...) in the tab bar. */}
      <Tabs.Screen name="bookings"        options={{ href: null }} />
      <Tabs.Screen name="crm"             options={{ href: null }} />
      <Tabs.Screen name="kitchen"         options={{ href: null }} />
      <Tabs.Screen name="marketing"       options={{ href: null }} />
      <Tabs.Screen name="predictions"     options={{ href: null }} />
      <Tabs.Screen name="reports"         options={{ href: null }} />
      <Tabs.Screen name="staff"           options={{ href: null }} />
      <Tabs.Screen name="stafftime"       options={{ href: null }} />
      <Tabs.Screen name="training"        options={{ href: null }} />
      <Tabs.Screen name="trends"          options={{ href: null }} />
      <Tabs.Screen name="waste"           options={{ href: null }} />
    </Tabs>
  );
}

function TabIcon({ icon, color }) {
  const { Text } = require('react-native');
  return <Text style={{ fontSize: 20 }}>{icon}</Text>;
}
