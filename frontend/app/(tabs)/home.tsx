import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  Alert,
  RefreshControl,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
import { useAuthStore } from '../../store/authStore';
import { gameAPI, Subject } from '../../services/api';
import { Ionicons } from '@expo/vector-icons';
import { LinearGradient } from 'expo-linear-gradient';

export default function HomeScreen() {
  const router = useRouter();
  const user = useAuthStore((state) => state.user);
  const updateUser = useAuthStore((state) => state.updateUser);
  
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const loadData = async () => {
    try {
      const subjectsData = await gameAPI.getSubjects();
      setSubjects(subjectsData);
    } catch (error) {
      Alert.alert('Error', 'Failed to load subjects');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const onRefresh = () => {
    setRefreshing(true);
    loadData();
  };

  const handleSubjectPress = (subject: Subject) => {
    if (!user) return;
    
    if (user.currentHp <= 0) {
      Alert.alert(
        'No HP Left',
        'You have no HP remaining. You need to restore your HP before battling.',
        [
          { text: 'OK' }
        ]
      );
      return;
    }

    router.push(`/battle/${subject.id}` as any);
  };

  const calculateXpForNextLevel = (level: number) => {
    let totalXpNeeded = 0;
    for (let i = 1; i <= level; i++) {
      totalXpNeeded += 100 * i;
    }
    return totalXpNeeded;
  };

  const getXpProgress = () => {
    if (!user) return 0;
    const currentLevelXpStart = calculateXpForNextLevel(user.currentLevel - 1);
    const nextLevelXp = calculateXpForNextLevel(user.currentLevel);
    const xpInCurrentLevel = user.totalXp - currentLevelXpStart;
    const xpNeededForLevel = nextLevelXp - currentLevelXpStart;
    return (xpInCurrentLevel / xpNeededForLevel) * 100;
  };

  if (loading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color="#8B0000" />
      </View>
    );
  }

  return (
    <SafeAreaView style={styles.container} edges={['top']}>
      <ScrollView
        contentContainerStyle={styles.scrollContent}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor="#8B0000" />
        }
      >
        {/* Header */}
        <View style={styles.header}>
          <View>
            <Text style={styles.greeting}>Welcome back,</Text>
            <Text style={styles.userName}>{user?.name || 'Student'}!</Text>
          </View>
          <View style={styles.levelBadge}>
            <Text style={styles.levelText}>Lv {user?.currentLevel || 1}</Text>
          </View>
        </View>

        {/* Stats Card */}
        <View style={styles.statsCard}>
          <View style={styles.statRow}>
            <View style={styles.stat}>
              <Ionicons name="flash" size={24} color="#FFD700" />
              <Text style={styles.statLabel}>XP</Text>
              <Text style={styles.statValue}>{user?.totalXp || 0}</Text>
            </View>
            <View style={styles.divider} />
            <View style={styles.stat}>
              <Ionicons name="heart" size={24} color="#DC143C" />
              <Text style={styles.statLabel}>HP</Text>
              <Text style={styles.statValue}>
                {user?.currentHp || 0}/{user?.maxHp || 100}
              </Text>
            </View>
            <View style={styles.divider} />
            <View style={styles.stat}>
              <Ionicons name="trophy" size={24} color="#8B0000" />
              <Text style={styles.statLabel}>Level</Text>
              <Text style={styles.statValue}>{user?.currentLevel || 1}</Text>
            </View>
          </View>

          {/* XP Progress Bar */}
          <View style={styles.progressContainer}>
            <View style={styles.progressBar}>
              <View
                style={[
                  styles.progressFill,
                  { width: `${getXpProgress()}%` },
                ]}
              />
            </View>
            <Text style={styles.progressText}>
              {Math.round(getXpProgress())}% to Level {(user?.currentLevel || 1) + 1}
            </Text>
          </View>
        </View>

        {/* HP Warning */}
        {user && user.currentHp < 30 && (
          <View style={styles.warningCard}>
            <Ionicons name="warning" size={20} color="#FF6B6B" />
            <Text style={styles.warningText}>
              {user.currentHp === 0
                ? 'HP depleted! You cannot battle until HP is restored.'
                : 'Low HP! Be careful in your next battle.'}
            </Text>
          </View>
        )}

        {/* Subjects Section */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Choose Your Subject</Text>
          <Text style={styles.sectionSubtitle}>Select a subject to start battling</Text>
        </View>

        <View style={styles.subjectsGrid}>
          {subjects.map((subject, index) => (
            <TouchableOpacity
              key={subject.id}
              style={[
                styles.subjectCard,
                user && user.currentHp <= 0 && styles.subjectCardDisabled,
              ]}
              onPress={() => handleSubjectPress(subject)}
              disabled={user ? user.currentHp <= 0 : false}
            >
              <View style={styles.subjectIcon}>
                <Ionicons
                  name={[
                    'water',
                    'flask',
                    'bug',
                    'shield-checkmark',
                    'eye',
                  ][index] as any}
                  size={32}
                  color="#8B0000"
                />
              </View>
              <Text style={styles.subjectName}>{subject.name}</Text>
              <Text style={styles.subjectDescription}>{subject.description}</Text>
            </TouchableOpacity>
          ))}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F5F5F5',
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#F5F5F5',
  },
  scrollContent: {
    padding: 16,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 24,
  },
  greeting: {
    fontSize: 16,
    color: '#666',
  },
  userName: {
    fontSize: 28,
    fontWeight: 'bold',
    color: '#333',
  },
  levelBadge: {
    backgroundColor: '#8B0000',
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 20,
  },
  levelText: {
    color: '#FFFFFF',
    fontSize: 16,
    fontWeight: 'bold',
  },
  statsCard: {
    backgroundColor: '#FFFFFF',
    borderRadius: 16,
    padding: 20,
    marginBottom: 16,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 8,
    elevation: 3,
  },
  statRow: {
    flexDirection: 'row',
    justifyContent: 'space-around',
    marginBottom: 16,
  },
  stat: {
    alignItems: 'center',
    flex: 1,
  },
  statLabel: {
    fontSize: 12,
    color: '#666',
    marginTop: 4,
  },
  statValue: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#333',
    marginTop: 2,
  },
  divider: {
    width: 1,
    backgroundColor: '#E0E0E0',
  },
  progressContainer: {
    marginTop: 8,
  },
  progressBar: {
    height: 8,
    backgroundColor: '#E0E0E0',
    borderRadius: 4,
    overflow: 'hidden',
  },
  progressFill: {
    height: '100%',
    backgroundColor: '#FFD700',
  },
  progressText: {
    fontSize: 12,
    color: '#666',
    textAlign: 'center',
    marginTop: 8,
  },
  warningCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#FFF3F3',
    borderRadius: 12,
    padding: 16,
    marginBottom: 16,
    borderLeftWidth: 4,
    borderLeftColor: '#FF6B6B',
  },
  warningText: {
    flex: 1,
    fontSize: 14,
    color: '#FF6B6B',
    marginLeft: 12,
    fontWeight: '500',
  },
  section: {
    marginBottom: 16,
  },
  sectionTitle: {
    fontSize: 22,
    fontWeight: 'bold',
    color: '#333',
  },
  sectionSubtitle: {
    fontSize: 14,
    color: '#666',
    marginTop: 4,
  },
  subjectsGrid: {
    gap: 12,
  },
  subjectCard: {
    backgroundColor: '#FFFFFF',
    borderRadius: 16,
    padding: 20,
    marginBottom: 12,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 8,
    elevation: 3,
  },
  subjectCardDisabled: {
    opacity: 0.5,
  },
  subjectIcon: {
    width: 60,
    height: 60,
    borderRadius: 30,
    backgroundColor: '#FFF0F0',
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: 12,
  },
  subjectName: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#333',
    marginBottom: 4,
  },
  subjectDescription: {
    fontSize: 14,
    color: '#666',
  },
});
