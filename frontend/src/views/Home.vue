<template>
  <div class="home">
    <el-row :gutter="20">
      <el-col :span="6">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>今日外呼</span>
              <el-tag type="primary">实时</el-tag>
            </div>
          </template>
          <div class="stat-value">{{ stats.todayCalls }}</div>
          <div class="stat-label">通</div>
        </el-card>
      </el-col>
      
      <el-col :span="6">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>接通率</span>
              <el-tag type="success">+5%</el-tag>
            </div>
          </template>
          <div class="stat-value">{{ stats.connectRate }}%</div>
          <div class="stat-label">较昨日</div>
        </el-card>
      </el-col>
      
      <el-col :span="6">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>进行中任务</span>
            </div>
          </template>
          <div class="stat-value">{{ stats.runningTasks }}</div>
          <div class="stat-label">个</div>
        </el-card>
      </el-col>
      
      <el-col :span="6">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>待回访客户</span>
            </div>
          </template>
          <div class="stat-value">{{ stats.pendingCustomers }}</div>
          <div class="stat-label">人</div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" class="mt-20">
      <el-col :span="12">
        <el-card>
          <template #header>
            <span>最近任务</span>
          </template>
          <el-table :data="recentTasks" style="width: 100%">
            <el-table-column prop="name" label="任务名称" />
            <el-table-column prop="status" label="状态">
              <template #default="{ row }">
                <el-tag :type="getStatusType(row.status)">{{ getStatusText(row.status) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="progress" label="进度">
              <template #default="{ row }">
                <el-progress :percentage="row.progress" />
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      
      <el-col :span="12">
        <el-card>
          <template #header>
            <span>实时通话</span>
          </template>
          <el-empty v-if="activeCalls.length === 0" description="暂无进行中的通话" />
          <el-timeline v-else>
            <el-timeline-item
              v-for="call in activeCalls"
              :key="call.id"
              :type="call.type"
              :timestamp="call.time"
            >
              {{ call.customerName }} - {{ call.status }}
            </el-timeline-item>
          </el-timeline>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'

const stats = ref({
  todayCalls: 128,
  connectRate: 78.5,
  runningTasks: 5,
  pendingCustomers: 342
})

const recentTasks = ref([
  { id: 1, name: '3月满意度回访', status: 'running', progress: 65 },
  { id: 2, name: '产品使用调研', status: 'completed', progress: 100 },
  { id: 3, name: '服务评价回访', status: 'pending', progress: 0 }
])

const activeCalls = ref([
  { id: 1, customerName: '张三', status: '问答中', type: 'primary', time: '10:23' },
  { id: 2, customerName: '李四', status: '开场白', type: 'success', time: '10:25' }
])

const getStatusType = (status: string) => {
  const map: Record<string, string> = {
    running: 'primary',
    completed: 'success',
    pending: 'info'
  }
  return map[status] || 'info'
}

const getStatusText = (status: string) => {
  const map: Record<string, string> = {
    running: '进行中',
    completed: '已完成',
    pending: '待开始'
  }
  return map[status] || status
}

onMounted(() => {
  // 加载统计数据
})
</script>

<style scoped>
.home {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.stat-value {
  font-size: 36px;
  font-weight: bold;
  color: #303133;
  text-align: center;
}

.stat-label {
  text-align: center;
  color: #909399;
  margin-top: 10px;
}

.mt-20 {
  margin-top: 20px;
}
</style>
