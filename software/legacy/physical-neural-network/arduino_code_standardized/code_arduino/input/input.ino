/*
 * INPUT16 controller for the 5-output, 2-sample-channel experiment.
 *
 * Sample order and test-cycle schedule are taken from
 * code_arduino_duty50%_5_2samples2/input_number/input_number.ino.
 * Every sample is ON for 200 ms, then OFF for 1000 ms.
 */

const bool RELAY_ACTIVE_LOW = false;
const unsigned long BASELINE_TIME_MS = 5000; 
const unsigned long PULSE_ON_TIME_MS = 200;
const unsigned long PULSE_OFF_TIME_MS = 1000;

// Array indices 0-15 correspond to input electrodes 1-16.
const uint8_t outputPins[] = {
  0, 1, 2, 3,
  4, 5, 6, 7,
  8, 9, 10, 11,
  12, 13, 14, 15
};
const uint8_t NUM_INPUT_PINS = sizeof(outputPins) / sizeof(outputPins[0]);

// INPUT16 sendPin -> OUTPUT5 receivePin.
// INPUT16 receivePin <- OUTPUT5 sendPin.
const uint8_t sendPin = 20;
const uint8_t receivePin = 21;

// Pattern IDs 0-9 map to the original four-channel input patterns.
const uint8_t inputPatterns[10][4] = {
  {0, 4, 8, 12},
  {2, 6, 10, 14},
  {0, 1, 2, 3},
  {8, 9, 10, 11},
  {0, 1, 4, 5},
  {10, 11, 14, 15},
  {0, 5, 10, 15},
  {3, 6, 9, 12},
  {4, 6, 8, 10},
  {5, 7, 9, 11}
};

// Original 200-sample training order from 5_2samples2.
const uint8_t trainingSamples[] = {
  0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 1, 0, 2, 5, 6, 3, 7, 4, 9, 8,
  2, 1, 0, 6, 7, 4, 3, 2, 5, 1, 9, 0, 8, 6, 3, 7, 1, 4, 5, 0,
  6, 2, 8, 3, 9, 1, 7, 6, 4, 0, 2, 5, 9, 3, 7, 0, 1, 9, 4, 6,
  7, 5, 3, 2, 0, 4, 2, 7, 8, 3, 1, 6, 9, 5, 8, 7, 0, 2, 4, 6,
  3, 9, 8, 1, 5, 4, 2, 7, 9, 1, 8, 6, 0, 3, 4, 1, 9, 5, 7, 6,
  0, 2, 3, 8, 9, 5, 4, 1, 6, 3, 7, 9, 0, 8, 6, 1, 4, 3, 9, 2,
  5, 0, 7, 4, 5, 8, 1, 9, 2, 0, 6, 3, 5, 7, 4, 9, 8, 1, 7, 6,
  5, 2, 1, 0, 8, 9, 3, 1, 7, 4, 6, 9, 5, 8, 0, 3, 2, 7, 8, 5,
  2, 6, 4, 1, 0, 3, 6, 7, 5, 8, 9, 5, 4, 8, 0, 3, 2, 7, 8, 2,
  6, 4, 8, 3, 1, 5, 0, 6, 2, 7, 4, 8, 3, 9, 1, 9, 5, 0, 4, 2
};

// Original 20-sample test order from 5_2samples2.
const uint8_t testSamples[] = {
  0, 1, 2, 3, 4, 5, 6, 7, 8, 9,
  8, 3, 9, 4, 1, 7, 6, 5, 0, 2
};

const uint8_t testCycles[] = {
  1, 7, 10, 13, 16, 19, 22, 25, 28, 31,
  34, 37, 40, 43, 46, 49, 52, 55, 58
};

const uint16_t TRAINING_SAMPLE_COUNT = sizeof(trainingSamples) / sizeof(trainingSamples[0]);
const uint16_t TEST_SAMPLE_COUNT = sizeof(testSamples) / sizeof(testSamples[0]);
const uint8_t TEST_CYCLE_COUNT = sizeof(testCycles) / sizeof(testCycles[0]);

uint32_t cycleCount = 0;

void setup()
{
  for (uint8_t i = 0; i < NUM_INPUT_PINS; i++)
  {
    pinMode(outputPins[i], OUTPUT);
    writeRelay(i, false);
  }

  pinMode(sendPin, OUTPUT);
  pinMode(receivePin, INPUT);
  digitalWrite(sendPin, LOW);
  allInputsOff();

  delay(BASELINE_TIME_MS);
}

void loop()
{
  cycleCount++;
  const bool testCycle = isTestCycle(cycleCount);
  const uint16_t sampleCount = testCycle ? TEST_SAMPLE_COUNT : TRAINING_SAMPLE_COUNT;   //区分采样数

  for (uint16_t sampleIndex = 0; sampleIndex < sampleCount; sampleIndex++)  //采样数目递增，随机采样顺序
  {
    // Match the reference synchronization points: every round starts
    // synchronized, with one additional sync halfway through training.
    if (sampleIndex == 0 || (!testCycle && sampleIndex%10 == 0))
    {
      syncWithOutputBoard();    //同步
    }

    const uint8_t patternId = testCycle
      ? testSamples[sampleIndex]
      : trainingSamples[sampleIndex];

    activateInputPattern(patternId);
    delay(PULSE_ON_TIME_MS);

    allInputsOff();
    delay(PULSE_OFF_TIME_MS);
  }
}

bool isTestCycle(uint32_t cycleNumber)  //判断当前轮次是否为测试轮
{
  for (uint8_t i = 0; i < TEST_CYCLE_COUNT; i++)
  {
    if (cycleNumber == testCycles[i])
    {
      return true;
    }
  }
  return false;
}

void syncWithOutputBoard()  //同步输入和输出
{
  allInputsOff();
  digitalWrite(sendPin, HIGH);

  while (digitalRead(receivePin) == LOW)
  {
    delay(5);
  }

  delay(10);
  digitalWrite(sendPin, LOW);

  while (digitalRead(receivePin) == HIGH)
  {
    delay(5);
  }

  delay(10);
}

void activateInputPattern(uint8_t patternId)
{
  allInputsOff();
  if (patternId >= 10)
  {
    return;
  }

  for (uint8_t i = 0; i < 4; i++)
  {
    writeRelay(inputPatterns[patternId][i], true);
  }
}

void allInputsOff()
{
  for (uint8_t i = 0; i < NUM_INPUT_PINS; i++)
  {
    writeRelay(i, false);
  }
}

void writeRelay(uint8_t pinIndex, bool on)
{
  if (pinIndex >= NUM_INPUT_PINS)
  {
    return;
  }

  if (RELAY_ACTIVE_LOW)
  {
    digitalWrite(outputPins[pinIndex], on ? LOW : HIGH);
  }
  else
  {
    digitalWrite(outputPins[pinIndex], on ? HIGH : LOW);
  }
}
