import React, { useState, useEffect } from 'react';
import { Row, Col, Card, Statistic, Typography, Table, Tag, Space } from 'antd';
import {
  UserOutlined,
  PhoneOutlined,
  DollarOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined
} from '@ant-design/icons';
import axios from 'axios';

const { Title } = Typography;

interface SystemStatus {
  sip_server: {
    running: boolean;
    active_transactions: number;
    registrations: number;
  };
  call_manager: {
    active_calls: number;
  };
  database: {
    connected: boolean;
  };
  redis: {
    connected: boolean;
  };
}

const Dashboard: React.FC = () => {
  const [systemStatus, setSystemStatus] = useState<SystemStatus | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchSystemStatus();
    const interval = setInterval(fetchSystemStatus, 5000); // Refresh every 5 seconds
    return () => clearInterval(interval);
  }, []);

  const fetchSystemStatus = async () => {
    try {
      const response = await axios.get('/status');
      setSystemStatus(response.data);
    } catch (error) {
      console.error('Failed to fetch system status:', error);
    } finally {
      setLoading(false);
    }
  };

  const statusColumns = [
    {
      title: 'Service',
      dataIndex: 'service',
      key: 'service',
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: (status: boolean) => (
        <Tag color={status ? 'green' : 'red'} icon={status ? <CheckCircleOutlined /> : <CloseCircleOutlined />}>
          {status ? 'Running' : 'Stopped'}
        </Tag>
      ),
    },
    {
      title: 'Details',
      dataIndex: 'details',
      key: 'details',
    },
  ];

  const statusData = systemStatus ? [
    {
      key: '1',
      service: 'SIP Server',
      status: systemStatus.sip_server.running,
      details: `${systemStatus.sip_server.registrations} registrations, ${systemStatus.sip_server.active_transactions} transactions`,
    },
    {
      key: '2',
      service: 'Database',
      status: systemStatus.database.connected,
      details: systemStatus.database.connected ? 'Connected' : 'Disconnected',
    },
    {
      key: '3',
      service: 'Redis',
      status: systemStatus.redis.connected,
      details: systemStatus.redis.connected ? 'Connected' : 'Disconnected',
    },
  ] : [];

  return (
    <div>
      <Title level={2}>Dashboard</Title>
      
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="Active Calls"
              value={systemStatus?.call_manager.active_calls || 0}
              prefix={<PhoneOutlined />}
              valueStyle={{ color: '#3f8600' }}
            />
          </Card>
        </Col>
        
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="Registered Devices"
              value={systemStatus?.sip_server.registrations || 0}
              prefix={<UserOutlined />}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="Active Transactions"
              value={systemStatus?.sip_server.active_transactions || 0}
              prefix={<DollarOutlined />}
              valueStyle={{ color: '#722ed1' }}
            />
          </Card>
        </Col>
        
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="System Status"
              value={systemStatus?.sip_server.running ? "Online" : "Offline"}
              prefix={systemStatus?.sip_server.running ? <CheckCircleOutlined /> : <CloseCircleOutlined />}
              valueStyle={{ 
                color: systemStatus?.sip_server.running ? '#3f8600' : '#cf1322' 
              }}
            />
          </Card>
        </Col>
      </Row>

      <Card title="System Services" loading={loading}>
        <Table
          columns={statusColumns}
          dataSource={statusData}
          pagination={false}
          size="middle"
        />
      </Card>
    </div>
  );
};

export default Dashboard;