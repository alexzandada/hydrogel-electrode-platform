/*                                                                          
   * INPUT16 单模式 A 控制程序                                                
   * 加入双板握手版本                                                         
   *                                                                          
   * 时序：                                                                   
   * 1. 与 OUTPUT5 控制板握手同步                                             
   * 2. baseline 5000 ms                                                      
   * 3. A ON 200 ms / OFF 1000 ms                                             
   * 4. A ON 200 ms / OFF 1000 ms                                             
   * 5. A ON 200 ms / OFF 1000 ms                                             
   * 6. final rest 60000 ms                                                   
   *                                                                          
   * A = {1, 5, 9, 13}                                                        
   * 对应 outputPins 索引 {0, 4, 8, 12}                                       
   */                                                                         
                                                                              
  const bool RELAY_ACTIVE_LOW = false;                                        
  // 如果你的继电器模块是低电平触发，改成 true。                              
  // 如果 HIGH = 导通，保持 false。                                           
                                                                              
  const unsigned long BASELINE_TIME_MS = 5000;                                
  const unsigned long PULSE_ON_TIME_MS = 200;                                 
  const unsigned long PULSE_OFF_TIME_MS = 1000;                               
  const unsigned long FINAL_REST_TIME_MS = 60000;                             
                                                                              
  const int PULSE_NUMBER = 3;                                                 
                                                                              
  // 16 路输入电极控制引脚。                                                  
  // 数组索引 0-15 对应输入电极 1-16。                                        
  const int outputPins[] = {                                                  
    0, 1, 2, 3,                                                               
    4, 5, 6, 7,                                                               
    8, 9, 10, 11,                                                             
    12, 13, 14, 15                                                            
  };                                                                          
                                                                              
  const int numPins = sizeof(outputPins) / sizeof(outputPins[0]);             
                                                                              
  // 双板握手引脚                                                             
  const int sendPin = 20;     // INPUT16 发送准备信号到 OUTPUT5               
  const int receivePin = 21;  // INPUT16 接收 OUTPUT5 的准备信号              
                                                                              
  // A 模式：输入电极 {1, 5, 9, 13}                                           
  // 对应 outputPins 索引 {0, 4, 8, 12}                                       
  const int patternA[] = {0, 4, 8, 12};                                       
  const int patternALength = sizeof(patternA) / sizeof(patternA[0]);          
                                                                              
  bool hasRun = false;                                                        

  void setup()                                                                
  {                                                                           
    for (int i = 0; i < numPins; i++)                                         
    {                                                                         
      pinMode(outputPins[i], OUTPUT);                                         
      writeRelay(i, false);                                                   
    }                                                                         
                                                                              
    pinMode(sendPin, OUTPUT);                                                 
    pinMode(receivePin, INPUT);                                               
                                                                              
    digitalWrite(sendPin, LOW);                                               
                                                                              
    allInputsOff();                                                           
  }                                                                           
                                                                              
  void loop()                                                                 
  {                                                                           
    if (hasRun)                                                               
    {                                                                         
      allInputsOff();                                                         
      return;                                                                 
    }                                                                         
                                                                              
    hasRun = true;                                                            
                                                                              
    syncWithOutputBoard();                                                    
                                                                              
    runPatternAOnce();                                                        
                                                                              
    allInputsOff();                                                           
                                                                              
    while (true)                                                              
    {                                                                         
      allInputsOff();                                                         
      delay(1000);                                                            
    }                                                                         
  }                                                                           
                                                                              
  void syncWithOutputBoard()                                                  
  {                                                                           
    allInputsOff();                                                           
                                                                              
    // 通知 OUTPUT5：INPUT16 已准备好                                         
    digitalWrite(sendPin, HIGH);                                              
                                                                              
    // 等待 OUTPUT5 准备好                                                    
    while (digitalRead(receivePin) == LOW)                                    
    {                                                                         
      delay(5);                                                               
    }                                                                         
                                                                              
    delay(10);                                                                
                                                                              
    // INPUT16 释放准备信号                                                   
    digitalWrite(sendPin, LOW);                                               
                                                                              
    // 等待 OUTPUT5 释放准备信号，完成一次握手                                
    while (digitalRead(receivePin) == HIGH)                                   
    {                                                                         
      delay(5);                                                               
    }                                                                         
                                                                              
    delay(10);                                                                
  }                                                                           
                                                                              
  void runPatternAOnce()                                                      
  {                                                                           
    // baseline 静置                                                          
    allInputsOff();                                                           
    delay(BASELINE_TIME_MS);                                                  
                                                                              
    // 连续 3 个 A 模式脉冲                                                   
    for (int pulse = 0; pulse < PULSE_NUMBER; pulse++)                        
    {                                                                         
      activatePatternA();                                                     
      delay(PULSE_ON_TIME_MS);                                                
                                                                              
      allInputsOff();                                                         
      delay(PULSE_OFF_TIME_MS);                                               
    }                                                                         
                                                                              
    // 最终静置                                                               
    allInputsOff();                                                           
    delay(FINAL_REST_TIME_MS);                                                
  }                                                                           
                                                                              
  void activatePatternA()                                                     
  {                                                                           
    allInputsOff();                                                           
                                                                              
    for (int i = 0; i < patternALength; i++)                                  
    {                                                                         
      int pinIndex = patternA[i];                                             
                                                                              
      if (pinIndex >= 0 && pinIndex < numPins)                                
      {
        writeRelay(pinIndex, true);                                           
      }                                                                       
    }                                                                         
  }                                                                           
                                                                              
  void allInputsOff()                                                         
  {                                                                           
    for (int i = 0; i < numPins; i++)                                         
    {                                                                         
      writeRelay(i, false);                                                   
    }                                                                         
  }                                                                           
                                                                              
  void writeRelay(int pinIndex, bool on)                                      
  {                                                                           
    if (pinIndex < 0 || pinIndex >= numPins)                                  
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