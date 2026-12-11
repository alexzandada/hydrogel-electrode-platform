/*
 * OUTPUT5 controller for the 5-output, 2-sample-channel experiment.
 *
 * Training cycles turn on the two channels corresponding to each sample.
 * Test cycles use the test_A_3 method and turn on all five channels together.
 * Every sample is ON for 200 ms, then OFF for 1000 ms.
 */

const bool RELAY_ACTIVE_LOW = false;
const unsigned long BASELINE_TIME_MS = 5000; 
const unsigned long PULSE_ON_TIME_MS = 200;
const unsigned long PULSE_OFF_TIME_MS = 1000;

// Array indices 0-4 correspond to output electrodes 1-5.
const uint8_t outputPins[] = {0, 1, 2, 3, 4};
const uint8_t NUM_OUTPUT_PINS = sizeof(outputPins) / sizeof(outputPins[0]);

// OUTPUT5 sendPin -> INPUT16 receivePin.
// OUTPUT5 receivePin <- INPUT16 sendPin.
const uint8_t sendPin = 21;
const uint8_t receivePin = 20;

// Pattern IDs 0-9 map to the original two-channel output combinations.
const uint8_t outputPatterns[10][2] = {
  {0, 4},
  {1, 4},
  {2, 4},
  {3, 4},
  {0, 3},
  {1, 3},
  {2, 3},
  {0, 2},
  {1, 2},
  {0, 1}
};

// Must remain identical to the INPUT16 training sequence.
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

const uint8_t testCycles[] = {
  1, 7, 10, 13, 16, 19, 22, 25, 28, 31,
  34, 37, 40, 43, 46, 49, 52, 55, 58
};

const uint16_t TRAINING_SAMPLE_COUNT = sizeof(trainingSamples) / sizeof(trainingSamples[0]);
const uint16_t TEST_SAMPLE_COUNT = 20;
const uint8_t TEST_CYCLE_COUNT = sizeof(testCycles) / sizeof(testCycles[0]);

uint32_t cycleCount = 0;

void setup()
{
  for (uint8_t i = 0; i < NUM_OUTPUT_PINS; i++)
  {
    pinMode(outputPins[i], OUTPUT);
    writeRelay(i, false);
  }

  pinMode(sendPin, OUTPUT);
  pinMode(receivePin, INPUT);
  digitalWrite(sendPin, LOW);
  allOutputsOff();

  delay(BASELINE_TIME_MS);
}

void loop()
{
  cycleCount++;
  const bool testCycle = isTestCycle(cycleCount);
  const uint16_t sampleCount = testCycle ? TEST_SAMPLE_COUNT : TRAINING_SAMPLE_COUNT;

  for (uint16_t sampleIndex = 0; sampleIndex < sampleCount; sampleIndex++)
  {
    if (sampleIndex == 0 || (!testCycle && sampleIndex%10 == 0))
    {
      syncWithInputBoard();
    }

    if (testCycle)
    {
      // test_A_3 output method: all five channels turn on together.
      allOutputsOn();
    }
    else
    {
      // Training method: the two channels for this sample turn on together.
      activateTrainingPattern(trainingSamples[sampleIndex]);
    }

    delay(PULSE_ON_TIME_MS);

    allOutputsOff();
    delay(PULSE_OFF_TIME_MS);
  }
}

bool isTestCycle(uint32_t cycleNumber)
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

void syncWithInputBoard()
{
  allOutputsOff();

  while (digitalRead(receivePin) == LOW)
  {
    delay(5);
  }

  digitalWrite(sendPin, HIGH);
  delay(10);

  while (digitalRead(receivePin) == HIGH)
  {
    delay(5);
  }

  digitalWrite(sendPin, LOW);
  delay(10);
}

void activateTrainingPattern(uint8_t patternId)
{
  allOutputsOff();
  if (patternId >= 10)
  {
    return;
  }

  writeRelay(outputPatterns[patternId][0], true);
  writeRelay(outputPatterns[patternId][1], true);
}

void allOutputsOn()
{
  for (uint8_t i = 0; i < NUM_OUTPUT_PINS; i++)
  {
    writeRelay(i, true);
  }
}

void allOutputsOff()
{
  for (uint8_t i = 0; i < NUM_OUTPUT_PINS; i++)
  {
    writeRelay(i, false);
  }
}

void writeRelay(uint8_t pinIndex, bool on)
{
  if (pinIndex >= NUM_OUTPUT_PINS)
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
