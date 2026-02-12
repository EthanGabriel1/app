import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  Alert,
  ActivityIndicator,
  Animated,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { useAuthStore } from '../../store/authStore';
import { gameAPI, Question } from '../../services/api';
import { Ionicons } from '@expo/vector-icons';
import { LinearGradient } from 'expo-linear-gradient';

export default function BattleScreen() {
  const router = useRouter();
  const { id: subjectId } = useLocalSearchParams<{ id: string }>();
  const user = useAuthStore((state) => state.user);
  const updateUser = useAuthStore((state) => state.updateUser);

  const [questions, setQuestions] = useState<Question[]>([]);
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
  const [playerHp, setPlayerHp] = useState(user?.currentHp || 100);
  const [enemyHp, setEnemyHp] = useState(100);
  const [loading, setLoading] = useState(true);
  const [selectedAnswer, setSelectedAnswer] = useState<number | null>(null);
  const [isAnswering, setIsAnswering] = useState(false);
  const [battleResult, setBattleResult] = useState<'win' | 'loss' | null>(null);
  const [showResult, setShowResult] = useState(false);
  const [xpEarned, setXpEarned] = useState(0);

  // Animations
  const playerShakeAnim = new Animated.Value(0);
  const enemyShakeAnim = new Animated.Value(0);
  const playerFlashAnim = new Animated.Value(1);
  const enemyFlashAnim = new Animated.Value(1);

  useEffect(() => {
    loadBattle();
  }, []);

  const loadBattle = async () => {
    try {
      const questionsData = await gameAPI.startBattle(subjectId);
      setQuestions(questionsData);
      setLoading(false);
    } catch (error: any) {
      Alert.alert('Error', error.response?.data?.detail || 'Failed to load battle');
      router.back();
    }
  };

  const shakeAnimation = (anim: Animated.Value) => {
    Animated.sequence([
      Animated.timing(anim, { toValue: 10, duration: 50, useNativeDriver: true }),
      Animated.timing(anim, { toValue: -10, duration: 50, useNativeDriver: true }),
      Animated.timing(anim, { toValue: 10, duration: 50, useNativeDriver: true }),
      Animated.timing(anim, { toValue: 0, duration: 50, useNativeDriver: true }),
    ]).start();
  };

  const flashAnimation = (anim: Animated.Value) => {
    Animated.sequence([
      Animated.timing(anim, { toValue: 0, duration: 100, useNativeDriver: true }),
      Animated.timing(anim, { toValue: 1, duration: 100, useNativeDriver: true }),
      Animated.timing(anim, { toValue: 0, duration: 100, useNativeDriver: true }),
      Animated.timing(anim, { toValue: 1, duration: 100, useNativeDriver: true }),
    ]).start();
  };

  const handleAnswerSelect = async (answerIndex: number) => {
    if (isAnswering || selectedAnswer !== null) return;

    setSelectedAnswer(answerIndex);
    setIsAnswering(true);

    try {
      const currentQuestion = questions[currentQuestionIndex];
      const response = await gameAPI.checkAnswer(currentQuestion.id, answerIndex);

      setTimeout(() => {
        if (response.correct) {
          // Correct answer - damage enemy
          flashAnimation(enemyFlashAnim);
          shakeAnimation(enemyShakeAnim);
          const newEnemyHp = Math.max(0, enemyHp - response.damage);
          setEnemyHp(newEnemyHp);

          if (newEnemyHp === 0) {
            // Player wins
            const xp = (currentQuestionIndex + 1) * 10;
            setXpEarned(xp);
            endBattle(true, xp);
          } else {
            // Continue to next question
            setTimeout(() => {
              moveToNextQuestion();
            }, 1000);
          }
        } else {
          // Wrong answer - damage player
          flashAnimation(playerFlashAnim);
          shakeAnimation(playerShakeAnim);
          const newPlayerHp = Math.max(0, playerHp - response.damage);
          setPlayerHp(newPlayerHp);

          if (newPlayerHp === 0) {
            // Player loses
            endBattle(false, 0);
          } else {
            // Continue to next question
            setTimeout(() => {
              moveToNextQuestion();
            }, 1000);
          }
        }
      }, 500);
    } catch (error) {
      Alert.alert('Error', 'Failed to submit answer');
      setIsAnswering(false);
      setSelectedAnswer(null);
    }
  };

  const moveToNextQuestion = () => {
    if (currentQuestionIndex < questions.length - 1) {
      setCurrentQuestionIndex(currentQuestionIndex + 1);
      setSelectedAnswer(null);
      setIsAnswering(false);
    } else {
      // All questions answered - player wins if still alive
      const xp = questions.length * 10;
      setXpEarned(xp);
      endBattle(true, xp);
    }
  };

  const endBattle = async (isWin: boolean, xp: number) => {
    setBattleResult(isWin ? 'win' : 'loss');
    setShowResult(true);

    try {
      if (user) {
        // Update HP in backend
        await gameAPI.updateHp(playerHp);

        // End battle and get updated user
        const updatedUser = await gameAPI.endBattle(user.id, xp, isWin);
        updateUser(updatedUser);
      }
    } catch (error) {
      console.error('Failed to end battle:', error);
    }
  };

  const handleContinue = () => {
    router.back();
  };

  if (loading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color="#8B0000" />
      </View>
    );
  }

  if (showResult) {
    return (
      <SafeAreaView style={styles.container}>
        <View style={styles.resultContainer}>
          <View style={styles.resultCard}>
            <Ionicons
              name={battleResult === 'win' ? 'trophy' : 'close-circle'}
              size={80}
              color={battleResult === 'win' ? '#FFD700' : '#DC143C'}
            />
            <Text style={styles.resultTitle}>
              {battleResult === 'win' ? 'Victory!' : 'Defeat!'}
            </Text>
            <Text style={styles.resultMessage}>
              {battleResult === 'win'
                ? `Congratulations! You earned ${xpEarned} XP!`
                : 'Better luck next time. Keep studying!'}
            </Text>

            {battleResult === 'win' && (
              <View style={styles.rewardBox}>
                <Ionicons name="flash" size={32} color="#FFD700" />
                <Text style={styles.rewardText}>+{xpEarned} XP</Text>
              </View>
            )}

            <TouchableOpacity style={styles.continueButton} onPress={handleContinue}>
              <Text style={styles.continueButtonText}>Continue</Text>
            </TouchableOpacity>
          </View>
        </View>
      </SafeAreaView>
    );
  }

  const currentQuestion = questions[currentQuestionIndex];

  return (
    <SafeAreaView style={styles.container}>
      {/* Header */}
      <View style={styles.header}>
        <TouchableOpacity
          style={styles.backButton}
          onPress={() => {
            Alert.alert(
              'Forfeit Battle',
              'Are you sure you want to leave? Your progress will be lost.',
              [
                { text: 'Cancel', style: 'cancel' },
                {
                  text: 'Leave',
                  style: 'destructive',
                  onPress: () => router.back(),
                },
              ]
            );
          }}
        >
          <Ionicons name="close" size={28} color="#FFFFFF" />
        </TouchableOpacity>
        <Text style={styles.questionCounter}>
          Question {currentQuestionIndex + 1} / {questions.length}
        </Text>
        <View style={{ width: 40 }} />
      </View>

      {/* Battle Arena */}
      <View style={styles.arena}>
        {/* Enemy Section */}
        <View style={styles.characterSection}>
          <Animated.View
            style={[
              styles.enemyContainer,
              {
                transform: [{ translateX: enemyShakeAnim }],
                opacity: enemyFlashAnim,
              },
            ]}
          >
            <View style={styles.enemySprite}>
              <Ionicons name="skull" size={64} color="#DC143C" />
            </View>
            <Text style={styles.characterName}>Medical Monster</Text>
          </Animated.View>

          {/* Enemy HP Bar */}
          <View style={styles.hpBarContainer}>
            <View style={styles.hpBarLabel}>
              <Ionicons name="heart" size={16} color="#DC143C" />
              <Text style={styles.hpText}>HP: {enemyHp}/100</Text>
            </View>
            <View style={styles.hpBar}>
              <View
                style={[
                  styles.hpFill,
                  { width: `${enemyHp}%`, backgroundColor: '#DC143C' },
                ]}
              />
            </View>
          </View>
        </View>

        {/* VS Badge */}
        <View style={styles.vsBadge}>
          <Text style={styles.vsText}>VS</Text>
        </View>

        {/* Player Section */}
        <View style={styles.characterSection}>
          <Animated.View
            style={[
              styles.playerContainer,
              {
                transform: [{ translateX: playerShakeAnim }],
                opacity: playerFlashAnim,
              },
            ]}
          >
            <View style={styles.playerSprite}>
              <Ionicons name="person" size={64} color="#8B0000" />
            </View>
            <Text style={styles.characterName}>{user?.name || 'Player'}</Text>
          </Animated.View>

          {/* Player HP Bar */}
          <View style={styles.hpBarContainer}>
            <View style={styles.hpBarLabel}>
              <Ionicons name="heart" size={16} color="#228B22" />
              <Text style={styles.hpText}>HP: {playerHp}/100</Text>
            </View>
            <View style={styles.hpBar}>
              <View
                style={[
                  styles.hpFill,
                  { width: `${playerHp}%`, backgroundColor: '#228B22' },
                ]}
              />
            </View>
          </View>
        </View>
      </View>

      {/* Question Card */}
      <View style={styles.questionCard}>
        <Text style={styles.questionText}>{currentQuestion.text}</Text>

        <View style={styles.choicesContainer}>
          {currentQuestion.choices.map((choice, index) => (
            <TouchableOpacity
              key={index}
              style={[
                styles.choiceButton,
                selectedAnswer === index && styles.selectedChoice,
              ]}
              onPress={() => handleAnswerSelect(index)}
              disabled={isAnswering}
            >
              <View style={styles.choiceContent}>
                <View style={styles.choiceLabel}>
                  <Text style={styles.choiceLabelText}>
                    {String.fromCharCode(65 + index)}
                  </Text>
                </View>
                <Text style={styles.choiceText}>{choice}</Text>
              </View>
            </TouchableOpacity>
          ))}
        </View>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#1A1A2E',
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#1A1A2E',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 16,
    backgroundColor: '#16213E',
  },
  backButton: {
    width: 40,
    height: 40,
    justifyContent: 'center',
    alignItems: 'center',
  },
  questionCounter: {
    color: '#FFFFFF',
    fontSize: 16,
    fontWeight: 'bold',
  },
  arena: {
    flex: 1,
    padding: 16,
    justifyContent: 'space-around',
  },
  characterSection: {
    alignItems: 'center',
  },
  enemyContainer: {
    alignItems: 'center',
    marginBottom: 16,
  },
  enemySprite: {
    width: 100,
    height: 100,
    borderRadius: 50,
    backgroundColor: '#2D2D44',
    justifyContent: 'center',
    alignItems: 'center',
    borderWidth: 4,
    borderColor: '#DC143C',
  },
  playerContainer: {
    alignItems: 'center',
    marginBottom: 16,
  },
  playerSprite: {
    width: 100,
    height: 100,
    borderRadius: 50,
    backgroundColor: '#2D2D44',
    justifyContent: 'center',
    alignItems: 'center',
    borderWidth: 4,
    borderColor: '#8B0000',
  },
  characterName: {
    color: '#FFFFFF',
    fontSize: 18,
    fontWeight: 'bold',
    marginTop: 8,
  },
  hpBarContainer: {
    width: '100%',
    paddingHorizontal: 24,
  },
  hpBarLabel: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 8,
  },
  hpText: {
    color: '#FFFFFF',
    fontSize: 14,
    fontWeight: 'bold',
    marginLeft: 8,
  },
  hpBar: {
    height: 20,
    backgroundColor: '#2D2D44',
    borderRadius: 10,
    overflow: 'hidden',
    borderWidth: 2,
    borderColor: '#FFFFFF',
  },
  hpFill: {
    height: '100%',
  },
  vsBadge: {
    alignSelf: 'center',
    backgroundColor: '#FFD700',
    paddingHorizontal: 20,
    paddingVertical: 8,
    borderRadius: 20,
  },
  vsText: {
    color: '#1A1A2E',
    fontSize: 18,
    fontWeight: 'bold',
  },
  questionCard: {
    backgroundColor: '#FFFFFF',
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    padding: 20,
    paddingBottom: 32,
    minHeight: 280,
  },
  questionText: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#333',
    marginBottom: 20,
    lineHeight: 26,
  },
  choicesContainer: {
    gap: 12,
  },
  choiceButton: {
    borderWidth: 2,
    borderColor: '#E0E0E0',
    borderRadius: 12,
    padding: 16,
    backgroundColor: '#F9F9F9',
  },
  selectedChoice: {
    borderColor: '#8B0000',
    backgroundColor: '#FFF0F0',
  },
  choiceContent: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  choiceLabel: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: '#8B0000',
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 12,
  },
  choiceLabelText: {
    color: '#FFFFFF',
    fontSize: 16,
    fontWeight: 'bold',
  },
  choiceText: {
    flex: 1,
    fontSize: 16,
    color: '#333',
  },
  resultContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 24,
  },
  resultCard: {
    backgroundColor: '#FFFFFF',
    borderRadius: 24,
    padding: 32,
    alignItems: 'center',
    width: '100%',
    maxWidth: 400,
  },
  resultTitle: {
    fontSize: 32,
    fontWeight: 'bold',
    color: '#333',
    marginTop: 16,
  },
  resultMessage: {
    fontSize: 16,
    color: '#666',
    textAlign: 'center',
    marginTop: 12,
    lineHeight: 24,
  },
  rewardBox: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#FFF9E6',
    borderRadius: 16,
    padding: 20,
    marginTop: 24,
    borderWidth: 2,
    borderColor: '#FFD700',
  },
  rewardText: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#333',
    marginLeft: 12,
  },
  continueButton: {
    backgroundColor: '#8B0000',
    paddingHorizontal: 40,
    paddingVertical: 16,
    borderRadius: 12,
    marginTop: 24,
    width: '100%',
  },
  continueButtonText: {
    color: '#FFFFFF',
    fontSize: 18,
    fontWeight: 'bold',
    textAlign: 'center',
  },
});
