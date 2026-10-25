 /*                                                                          
   * OUTPUT5 单模式配套控制程序                                               
   * 对应 INPUT16 单模式 A + 双板握手版本                                     
   *                                                                          
   * 功能：                                                                   
   * 1. 控制 5 个输出电极；                                                   
   * 2. 无训练集、测试集、验证集概念；                                        
   * 3. 无串口调试；                                                          
   * 4. 与 INPUT16 控制板握手同步；                                           
   * 5. 在 INPUT16 输入脉冲期间，5 个输出电极全部导通；                       
   * 6. baseline、脉冲间隔、最终静置期间，5 个输出电极全部断开。              
   */                                                                         
                                                                              
  const bool RELAY_ACTIVE_LOW = false;                                        
  // 如果你的继电器模块是低电平触发，改成 true。                              
  // 如果 HIGH = 导通，保持 false。                                           
                                                                              
  const unsigned long BASELINE_TIME_MS = 5000;                                
  const unsigned long PULSE_ON_TIME_MS = 200;                                 
  const unsigned long PULSE_OFF_TIME_MS = 1000;                               
  const unsigned long FINAL_REST_TIME_MS = 60000;                             
                                                                              
  const int PULSE_NUMBER = 3;                                                 
                                                                              
  // 5 路输出电极控制引脚。                                                   
  // 数组索引 0-4 对应输出电极 1-5。                                          
  const int outputPins[] = {                                                  
    0, 1, 2, 3, 4                                                             
  };                                                                          
                                                                              
  const int numPins = sizeof(outputPins) / sizeof(outputPins[0]);             
                                                                              
  // 双板握手引脚                                                             
  // OUTPUT5 的 receivePin 应连接 INPUT16 的 sendPin                          
  // OUTPUT5 的 sendPin 应连接 INPUT16 的 receivePin                          
  const int sendPin = 21;     // OUTPUT5 发送准备信号到 INPUT16               
  const int receivePin = 20;  // OUTPUT5 接收 INPUT16 的准备信号              
                                                                              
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
                                                                              
    allOutputsOff();                                                          
  }                                                                           
                                                                              
  void loop()                                                                 
  {                                                                           
    if (hasRun)                                                               
    {                                                                         
      allOutputsOff();                                                        
      return;                                                                 
    }                                                                         
                                                                              
    hasRun = true;                                                            
                                                                              
    syncWithInputBoard();                                                     
                                                                              
    runOutputOnce();                                                          
                                                                              
    allOutputsOff();                                                          
                                                                              
    while (true)                                                              
    {                                                                         
      allOutputsOff();                                                        
      delay(1000);                                                            
    }                                                                         
  }                                                                           
                                                                              
  void syncWithInputBoard()                                                   
  {                                                                           
    allOutputsOff();                                                          
                                                                              
    // 等待 INPUT16 发出准备信号                                              
    while (digitalRead(receivePin) == LOW)                                    
    {                                                                         
      delay(5);                                                               
    }                                                                         
                                                                              
    // 通知 INPUT16：OUTPUT5 已准备好                                         
    digitalWrite(sendPin, HIGH);                                              
                                                                              
    delay(10);                                                                

    // 等待 INPUT16 释放准备信号                                              
    while (digitalRead(receivePin) == HIGH)                                   
    {                                                                         
      delay(5);                                                               
    }                                                                         
                                                                              
    // OUTPUT5 释放准备信号，握手完成                                         
    digitalWrite(sendPin, LOW);                                               
                                                                              
    delay(10);                                                                
  }                                                                           
                                                                              
  void runOutputOnce()                                                        
  {                                                                           
    // baseline 阶段：输出电极全部断开                                        
    allOutputsOff();                                                          
    delay(BASELINE_TIME_MS);                                                  
                                                                              
    // 与 INPUT16 的 3 个 A 模式输入脉冲同步                                  
    for (int pulse = 0; pulse < PULSE_NUMBER; pulse++)                        
    {                                                                         
      // INPUT16 输入脉冲期间，5 个输出电极全部导通                           
      allOutputsOn();                                                         
      delay(PULSE_ON_TIME_MS);                                                
                                                                              
      // 输入脉冲结束后，5 个输出电极全部断开                                 
      allOutputsOff();                                                        
      delay(PULSE_OFF_TIME_MS);                                               
    }                                                                         
                                                                              
    // 最终静置阶段：输出电极全部断开                                         
    allOutputsOff();                                                          
    delay(FINAL_REST_TIME_MS);                                                
  }                                                                           
                                                                              
  void allOutputsOn()                                                         
  {
    for (int i = 0; i < numPins; i++)                                         
    {                                                                         
      writeRelay(i, true);                                                    
    }                                                                         
  }                                                                           
                                                                              
  void allOutputsOff()                                                        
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