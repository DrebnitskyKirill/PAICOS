import React, { useState, useEffect } from 'react';
import './App.css';
import { Button } from './components/ui/button';
import { Input } from './components/ui/input';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './components/ui/card';
import { Badge } from './components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './components/ui/tabs';
import { ScrollArea } from './components/ui/scroll-area';
import { Avatar, AvatarFallback } from './components/ui/avatar';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from './components/ui/dialog';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './components/ui/select';
import { toast, Toaster } from 'sonner';
import { 
  MessageCircle, 
  Settings, 
  Calendar, 
  Mail, 
  CheckSquare, 
  Plane, 
  CreditCard,
  Shield,
  Clock,
  CheckCircle,
  AlertCircle,
  Send,
  Bot
} from 'lucide-react';
import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [currentUser, setCurrentUser] = useState(null);
  const [chatMessages, setChatMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId] = useState(() => `session_${Date.now()}`);
  const [services, setServices] = useState([]);
  const [userTasks, setUserTasks] = useState([]);
  const [permissions, setPermissions] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [showPermissionDialog, setShowPermissionDialog] = useState(false);
  const [selectedService, setSelectedService] = useState('');
  const [selectedPermissionLevel, setSelectedPermissionLevel] = useState('');

  // Initialize user on app start
  useEffect(() => {
    initializeUser();
    loadServices();
  }, []);

  // Load user data when user is set
  useEffect(() => {
    if (currentUser) {
      loadUserData();
    }
  }, [currentUser]);

  const initializeUser = async () => {
    try {
      // For MVP, create a demo user
      const userData = {
        name: 'Demo User',
        email: 'demo@paicos.ai'
      };

      const response = await axios.post(`${API}/users`, userData);
      setCurrentUser(response.data);
      toast.success('Добро пожаловать в PAICOS!');
    } catch (error) {
      console.error('Error creating user:', error);
      toast.error('Ошибка при создании пользователя');
    }
  };

  const loadServices = async () => {
    try {
      const response = await axios.get(`${API}/services`);
      setServices(response.data);
    } catch (error) {
      console.error('Error loading services:', error);
    }
  };

  const loadUserData = async () => {
    if (!currentUser) return;

    try {
      // Load tasks
      const tasksResponse = await axios.get(`${API}/users/${currentUser.id}/tasks`);
      setUserTasks(tasksResponse.data);

      // Load permissions
      const permissionsResponse = await axios.get(`${API}/users/${currentUser.id}/permissions`);
      setPermissions(permissionsResponse.data);

      // Load audit logs
      const auditResponse = await axios.get(`${API}/users/${currentUser.id}/audit`);
      setAuditLogs(auditResponse.data);
    } catch (error) {
      console.error('Error loading user data:', error);
    }
  };

  const sendMessage = async () => {
    if (!inputMessage.trim() || !currentUser) return;

    setIsLoading(true);
    const userMessage = inputMessage;
    setInputMessage('');

    // Add user message to chat
    setChatMessages(prev => [...prev, {
      id: Date.now(),
      type: 'user',
      content: userMessage,
      timestamp: new Date()
    }]);

    try {
      const response = await axios.post(`${API}/chat`, {
        user_id: currentUser.id,
        session_id: sessionId,
        message: userMessage
      });

      // Add AI response to chat
      setChatMessages(prev => [...prev, {
        id: Date.now() + 1,
        type: 'assistant',
        content: response.data.response,
        taskPlan: response.data.task_plan,
        suggestedActions: response.data.suggested_actions,
        timestamp: new Date()
      }]);

      // Reload user data to show any new tasks
      loadUserData();

    } catch (error) {
      console.error('Error sending message:', error);
      toast.error('Ошибка при отправке сообщения');
      
      setChatMessages(prev => [...prev, {
        id: Date.now() + 1,
        type: 'assistant',
        content: 'Извините, произошла ошибка. Попробуйте еще раз.',
        timestamp: new Date()
      }]);
    } finally {
      setIsLoading(false);
    }
  };

  const grantPermission = async () => {
    if (!selectedService || !selectedPermissionLevel || !currentUser) return;

    try {
      await axios.post(`${API}/users/${currentUser.id}/permissions`, {
        service_name: selectedService,
        permission_level: selectedPermissionLevel
      });

      toast.success('Разрешение предоставлено');
      setShowPermissionDialog(false);
      setSelectedService('');
      setSelectedPermissionLevel('');
      loadUserData();
    } catch (error) {
      console.error('Error granting permission:', error);
      toast.error('Ошибка при предоставлении разрешения');
    }
  };

  const getTaskStatusIcon = (status) => {
    switch (status) {
      case 'completed':
        return <CheckCircle className="h-4 w-4 text-green-600" />;
      case 'in_progress':
        return <Clock className="h-4 w-4 text-blue-600" />;
      case 'failed':
        return <AlertCircle className="h-4 w-4 text-red-600" />;
      default:
        return <Clock className="h-4 w-4 text-gray-600" />;
    }
  };

  const getServiceIcon = (serviceName) => {
    switch (serviceName) {
      case 'google_calendar':
        return <Calendar className="h-5 w-5" />;
      case 'gmail':
        return <Mail className="h-5 w-5" />;
      case 'notion':
        return <CheckSquare className="h-5 w-5" />;
      case 'travel_api':
        return <Plane className="h-5 w-5" />;
      case 'banking':
        return <CreditCard className="h-5 w-5" />;
      default:
        return <Settings className="h-5 w-5" />;
    }
  };

  const formatTimestamp = (timestamp) => {
    return new Date(timestamp).toLocaleString('ru-RU');
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-100">
      <Toaster position="top-right" />
      <div className="container mx-auto px-4 py-6">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div className="flex items-center space-x-3">
            <div className="bg-gradient-to-r from-blue-600 to-indigo-600 p-3 rounded-xl">
              <Bot className="h-8 w-8 text-white" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-gray-900">PAICOS</h1>
              <p className="text-gray-600">Персональный AI Chief of Staff</p>
            </div>
          </div>
          
          <div className="flex items-center space-x-4">
            {currentUser && (
              <div className="flex items-center space-x-2">
                <Avatar>
                  <AvatarFallback className="bg-blue-100 text-blue-600">
                    {currentUser.name.split(' ').map(n => n[0]).join('')}
                  </AvatarFallback>
                </Avatar>
                <span className="text-sm font-medium text-gray-700">{currentUser.name}</span>
              </div>
            )}
          </div>
        </div>

        <Tabs defaultValue="chat" className="space-y-6">
          <TabsList className="grid w-full grid-cols-5">
            <TabsTrigger value="chat" className="flex items-center space-x-2">
              <MessageCircle className="h-4 w-4" />
              <span>Чат</span>
            </TabsTrigger>
            <TabsTrigger value="tasks" className="flex items-center space-x-2">
              <CheckSquare className="h-4 w-4" />
              <span>Задачи</span>
            </TabsTrigger>
            <TabsTrigger value="travel" className="flex items-center space-x-2">
              <Plane className="h-4 w-4" />
              <span>Путешествия</span>
            </TabsTrigger>
            <TabsTrigger value="services" className="flex items-center space-x-2">
              <Settings className="h-4 w-4" />
              <span>Сервисы</span>
            </TabsTrigger>
            <TabsTrigger value="audit" className="flex items-center space-x-2">
              <Shield className="h-4 w-4" />
              <span>Аудит</span>
            </TabsTrigger>
          </TabsList>

          {/* Chat Tab */}
          <TabsContent value="chat">
            <Card className="h-[600px] flex flex-col">
              <CardHeader>
                <CardTitle className="flex items-center space-x-2">
                  <MessageCircle className="h-5 w-5" />
                  <span>AI Ассистент</span>
                </CardTitle>
                <CardDescription>
                  Опишите задачу, и я помогу вам её выполнить
                </CardDescription>
              </CardHeader>
              
              <CardContent className="flex-1 flex flex-col">
                <ScrollArea className="flex-1 pr-4 mb-4">
                  <div className="space-y-4">
                    {chatMessages.length === 0 && (
                      <div className="text-center py-8 text-gray-500">
                        <Bot className="h-12 w-12 mx-auto mb-4 text-gray-300" />
                        <p>Привет! Я PAICOS, ваш персональный AI-ассистент.</p>
                        <p>Расскажите, чем могу помочь?</p>
                      </div>
                    )}
                    
                    {chatMessages.map((message) => (
                      <div key={message.id} className={`flex ${message.type === 'user' ? 'justify-end' : 'justify-start'}`}>
                        <div className={`max-w-[80%] rounded-lg px-4 py-2 ${
                          message.type === 'user' 
                            ? 'bg-blue-600 text-white' 
                            : 'bg-white border shadow-sm'
                        }`}>
                          <p className="whitespace-pre-wrap">{message.content}</p>
                          {message.suggestedActions && message.suggestedActions.length > 0 && (
                            <div className="mt-2 space-y-1">
                              <p className="text-xs font-medium text-gray-600">Предлагаемые действия:</p>
                              {message.suggestedActions.map((action, index) => (
                                <Badge key={index} variant="secondary" className="text-xs mr-1">
                                  {action}
                                </Badge>
                              ))}
                            </div>
                          )}
                          <p className="text-xs mt-1 opacity-70">
                            {formatTimestamp(message.timestamp)}
                          </p>
                        </div>
                      </div>
                    ))}
                    
                    {isLoading && (
                      <div className="flex justify-start">
                        <div className="bg-white border shadow-sm rounded-lg px-4 py-2">
                          <p className="text-gray-600">AI печатает...</p>
                        </div>
                      </div>
                    )}
                  </div>
                </ScrollArea>
                
                <div className="flex space-x-2" data-testid="chat-input-container">
                  <Input
                    data-testid="chat-input"
                    placeholder="Напишите ваше сообщение..."
                    value={inputMessage}
                    onChange={(e) => setInputMessage(e.target.value)}
                    onKeyPress={(e) => e.key === 'Enter' && sendMessage()}
                    disabled={isLoading}
                  />
                  <Button 
                    data-testid="send-message-btn"
                    onClick={sendMessage} 
                    disabled={isLoading || !inputMessage.trim()}
                    className="px-3"
                  >
                    <Send className="h-4 w-4" />
                  </Button>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Tasks Tab */}
          <TabsContent value="tasks">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center space-x-2">
                  <CheckSquare className="h-5 w-5" />
                  <span>Активные задачи</span>
                </CardTitle>
                <CardDescription>
                  Задачи, созданные и выполняемые AI-ассистентом
                </CardDescription>
              </CardHeader>
              <CardContent>
                {userTasks.length === 0 ? (
                  <div className="text-center py-8 text-gray-500">
                    <CheckSquare className="h-12 w-12 mx-auto mb-4 text-gray-300" />
                    <p>Пока нет задач</p>
                    <p>Создайте задачу через чат с AI-ассистентом</p>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {userTasks.map((task) => (
                      <div key={task.id} className="border rounded-lg p-4" data-testid={`task-${task.id}`}>
                        <div className="flex items-start justify-between">
                          <div className="flex-1">
                            <div className="flex items-center space-x-2 mb-2">
                              {getTaskStatusIcon(task.status)}
                              <h3 className="font-medium">{task.title}</h3>
                              <Badge variant={task.status === 'completed' ? 'default' : 'secondary'}>
                                {task.status}
                              </Badge>
                            </div>
                            <p className="text-gray-600 text-sm">{task.description}</p>
                            <p className="text-xs text-gray-500 mt-2">
                              Создано: {formatTimestamp(task.created_at)}
                            </p>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* Services Tab */}
          <TabsContent value="services">
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <div>
                    <CardTitle className="flex items-center space-x-2">
                      <Settings className="h-5 w-5" />
                      <span>Интеграции сервисов</span>
                    </CardTitle>
                    <CardDescription>
                      Управление доступом к внешним сервисам
                    </CardDescription>
                  </div>
                  
                  <Dialog open={showPermissionDialog} onOpenChange={setShowPermissionDialog}>
                    <DialogTrigger asChild>
                      <Button data-testid="grant-permission-btn">
                        <Shield className="h-4 w-4 mr-2" />
                        Предоставить доступ
                      </Button>
                    </DialogTrigger>
                    <DialogContent>
                      <DialogHeader>
                        <DialogTitle>Предоставить разрешение</DialogTitle>
                        <DialogDescription>
                          Выберите сервис и уровень доступа
                        </DialogDescription>
                      </DialogHeader>
                      
                      <div className="space-y-4">
                        <div>
                          <label className="text-sm font-medium">Сервис</label>
                          <Select value={selectedService} onValueChange={setSelectedService}>
                            <SelectTrigger>
                              <SelectValue placeholder="Выберите сервис" />
                            </SelectTrigger>
                            <SelectContent>
                              {services.map((service) => (
                                <SelectItem key={service.name} value={service.name}>
                                  {service.display_name}
                                </SelectItem>
                              ))}
                            </SelectContent>
                          </Select>
                        </div>
                        
                        <div>
                          <label className="text-sm font-medium">Уровень доступа</label>
                          <Select value={selectedPermissionLevel} onValueChange={setSelectedPermissionLevel}>
                            <SelectTrigger>
                              <SelectValue placeholder="Выберите уровень" />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value="read">Только чтение</SelectItem>
                              <SelectItem value="write">Чтение и запись</SelectItem>
                              <SelectItem value="admin">Полный доступ</SelectItem>
                            </SelectContent>
                          </Select>
                        </div>
                        
                        <Button 
                          onClick={grantPermission} 
                          disabled={!selectedService || !selectedPermissionLevel}
                          className="w-full"
                          data-testid="confirm-permission-btn"
                        >
                          Предоставить доступ
                        </Button>
                      </div>
                    </DialogContent>
                  </Dialog>
                </div>
              </CardHeader>
              
              <CardContent>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {services.map((service) => {
                    const userPermission = permissions.find(p => p.service_name === service.name);
                    
                    return (
                      <div key={service.name} className="border rounded-lg p-4" data-testid={`service-${service.name}`}>
                        <div className="flex items-center space-x-3 mb-3">
                          {getServiceIcon(service.name)}
                          <div>
                            <h3 className="font-medium">{service.display_name}</h3>
                            <p className="text-sm text-gray-600">{service.description}</p>
                          </div>
                        </div>
                        
                        {userPermission ? (
                          <Badge className="bg-green-100 text-green-700">
                            Доступ: {userPermission.permission_level}
                          </Badge>
                        ) : (
                          <Badge variant="secondary">
                            Доступ не предоставлен
                          </Badge>
                        )}
                      </div>
                    );
                  })}
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Audit Tab */}
          <TabsContent value="audit">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center space-x-2">
                  <Shield className="h-5 w-5" />
                  <span>Журнал действий</span>
                </CardTitle>
                <CardDescription>
                  История всех действий AI-ассистента
                </CardDescription>
              </CardHeader>
              <CardContent>
                {auditLogs.length === 0 ? (
                  <div className="text-center py-8 text-gray-500">
                    <Shield className="h-12 w-12 mx-auto mb-4 text-gray-300" />
                    <p>Журнал действий пуст</p>
                  </div>
                ) : (
                  <ScrollArea className="h-[400px]">
                    <div className="space-y-3">
                      {auditLogs.map((log) => (
                        <div key={log.id} className="border rounded-lg p-3" data-testid={`audit-log-${log.id}`}>
                          <div className="flex items-center justify-between mb-2">
                            <div className="flex items-center space-x-2">
                              <CheckCircle className={`h-4 w-4 ${log.success ? 'text-green-600' : 'text-red-600'}`} />
                              <span className="font-medium text-sm">{log.action}</span>
                              {log.service && (
                                <Badge variant="outline" className="text-xs">
                                  {log.service}
                                </Badge>
                              )}
                            </div>
                            <span className="text-xs text-gray-500">
                              {formatTimestamp(log.timestamp)}
                            </span>
                          </div>
                          
                          {log.error_message && (
                            <p className="text-sm text-red-600">{log.error_message}</p>
                          )}
                        </div>
                      ))}
                    </div>
                  </ScrollArea>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}

export default App;