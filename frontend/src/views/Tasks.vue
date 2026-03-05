<template>
  <div class="tasks">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>回访任务列表</span>
          <el-button type="primary" @click="handleCreate">
            <el-icon><Plus /></el-icon>
            新建任务
          </el-button>
        </div>
      </template>

      <el-table :data="taskList" v-loading="loading" style="width: 100%">
        <el-table-column prop="name" label="任务名称" min-width="200" />
        
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" effect="dark">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column label="进度" width="200">
          <template #default="{ row }">
            <div class="progress-wrapper">
              <el-progress 
                :percentage="calculateProgress(row)" 
                :status="row.status === 'completed' ? 'success' : ''"
              />
              <span class="progress-text">
                {{ row.completed_customers }}/{{ row.total_customers }}
              </span>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        
        <el-table-column label="操作" width="250" fixed="right">
          <template #default="{ row }">
            <el-button 
              v-if="row.status === 'created'" 
              type="primary" 
              size="small"
              @click="handleStart(row)"
            >
              启动
            </el-button>
            
            <el-button 
              v-if="row.status === 'running'" 
              type="warning" 
              size="small"
              @click="handlePause(row)"
            >
              暂停
            </el-button>
            
            <el-button 
              type="primary" 
              size="small" 
              plain
              @click="handleView(row)"
            >
              详情
            </el-button>
            
            <el-button 
              type="danger" 
              size="small" 
              plain
              @click="handleDelete(row)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>

    <!-- 创建任务对话框 -->
    <el-dialog v-model="dialogVisible" title="新建回访任务" width="600px">
      <el-form :model="form" label-width="100px" :rules="rules" ref="formRef">
        <el-form-item label="任务名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入任务名称" />
        </el-form-item>
        
        <el-form-item label="话术模板" prop="template_id">
          <el-select v-model="form.template_id" placeholder="选择话术模板" style="width: 100%">
            <el-option 
              v-for="template in templates" 
              :key="template.id" 
              :label="template.name" 
              :value="template.id"
            />
          </el-select>
        </el-form-item>
        
        <el-form-item label="外呼时间">
          <el-time-picker
            v-model="form.schedule_config.start_time"
            placeholder="开始时间"
            style="width: 48%; margin-right: 4%"
          />
          <el-time-picker
            v-model="form.schedule_config.end_time"
            placeholder="结束时间"
            style="width: 48%"
          />
        </el-form-item>
        
        <el-form-item label="重试次数">
          <el-slider v-model="form.schedule_config.retry_count" :max="5" show-stops />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitting">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'

const router = useRouter()
const loading = ref(false)
const taskList = ref([])
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)

const dialogVisible = ref(false)
const submitting = ref(false)
const formRef = ref<FormInstance>()

const form = reactive({
  name: '',
  template_id: '',
  schedule_config: {
    start_time: null,
    end_time: null,
    retry_count: 3
  }
})

const rules: FormRules = {
  name: [{ required: true, message: '请输入任务名称', trigger: 'blur' }],
  template_id: [{ required: true, message: '请选择话术模板', trigger: 'change' }]
}

const templates = ref([
  { id: '1', name: '满意度回访模板' },
  { id: '2', name: '产品调研模板' },
  { id: '3', name: '服务评价模板' }
])

const fetchTasks = async () => {
  loading.value = true
  // TODO: 调用API获取任务列表
  taskList.value = [
    { 
      id: '1', 
      name: '3月满意度回访', 
      status: 'running',
      total_customers: 100,
      completed_customers: 65,
      created_at: '2026-03-01T10:00:00'
    },
    { 
      id: '2', 
      name: '产品使用调研', 
      status: 'completed',
      total_customers: 50,
      completed_customers: 50,
      created_at: '2026-02-28T14:00:00'
    }
  ]
  total.value = 2
  loading.value = false
}

const calculateProgress = (row: any) => {
  if (row.total_customers === 0) return 0
  return Math.round((row.completed_customers / row.total_customers) * 100)
}

const getStatusType = (status: string) => {
  const map: Record<string, string> = {
    created: 'info',
    running: 'primary',
    paused: 'warning',
    completed: 'success',
    failed: 'danger'
  }
  return map[status] || 'info'
}

const getStatusText = (status: string) => {
  const map: Record<string, string> = {
    created: '已创建',
    running: '进行中',
    paused: '已暂停',
    completed: '已完成',
    failed: '失败'
  }
  return map[status] || status
}

const formatDate = (date: string) => {
  return new Date(date).toLocaleString('zh-CN')
}

const handleCreate = () => {
  dialogVisible.value = true
  form.name = ''
  form.template_id = ''
}

const handleSubmit = async () => {
  if (!formRef.value) return
  await formRef.value.validate((valid) => {
    if (valid) {
      submitting.value = true
      // TODO: 调用创建API
      setTimeout(() => {
        submitting.value = false
        dialogVisible.value = false
        ElMessage.success('任务创建成功')
        fetchTasks()
      }, 1000)
    }
  })
}

const handleStart = (row: any) => {
  ElMessageBox.confirm('确认启动该任务？', '提示', {
    confirmButtonText: '确认',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(() => {
    ElMessage.success('任务已启动')
    fetchTasks()
  })
}

const handlePause = (row: any) => {
  ElMessageBox.confirm('确认暂停该任务？', '提示', {
    confirmButtonText: '确认',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(() => {
    ElMessage.success('任务已暂停')
    fetchTasks()
  })
}

const handleView = (row: any) => {
  router.push(`/tasks/${row.id}`)
}

const handleDelete = (row: any) => {
  ElMessageBox.confirm('确认删除该任务？此操作不可恢复', '警告', {
    confirmButtonText: '确认',
    cancelButtonText: '取消',
    type: 'danger'
  }).then(() => {
    ElMessage.success('任务已删除')
    fetchTasks()
  })
}

const handleSizeChange = (val: number) => {
  pageSize.value = val
  fetchTasks()
}

const handleCurrentChange = (val: number) => {
  page.value = val
  fetchTasks()
}

onMounted(() => {
  fetchTasks()
})
</script>

<style scoped>
.tasks {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.progress-wrapper {
  display: flex;
  align-items: center;
  gap: 10px;
}

.progress-text {
  font-size: 12px;
  color: #909399;
  white-space: nowrap;
}

.pagination {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}
</style>
