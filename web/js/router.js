// راوتر بسيط داخل نافذة واحدة (SPA-like).
// كل المسارات هنا مؤكدة فعليًا من كود الـ Backend (لا يوجد أي مسار افتراضي/مخمّن بعد الآن).

const content = document.getElementById('content');
// أيقونات الوحدات: ملفات SVG داخل src/assets/icons/<name>.svg تُلوَّن وتُجسَّم ديناميكيًا
// (تدرّج لوني + بريق زجاجي) حسب لون كل تصنيف، عبر tileIconStyle بالأسفل

// دالة مساعدة: تفتيح/تغميق لون HEX بنسبة معيّنة - تُستخدم لبناء تدرّج لوني (Gradient)
// يعطي إحساس "مجسّم/3D" لكل أيقونة انطلاقًا من لون تصنيفها الأساسي فقط
function shadeColor(hex, percent) {
  const num = parseInt(hex.replace('#', ''), 16);
  let r = (num >> 16) + Math.round(255 * percent / 100);
  let g = ((num >> 8) & 0x00FF) + Math.round(255 * percent / 100);
  let b = (num & 0x0000FF) + Math.round(255 * percent / 100);
  r = Math.max(0, Math.min(255, r));
  g = Math.max(0, Math.min(255, g));
  b = Math.max(0, Math.min(255, b));
  return '#' + (0x1000000 + r * 0x10000 + g * 0x100 + b).toString(16).slice(1);
}
// يبني خاصية style الخاصة بأيقونة "مجسّمة" (تدرّج + بريق) اعتمادًا على لون التصنيف واسم الأيقونة
function tileIconStyle(color, icon) {
  const light = shadeColor(color, 28);
  const dark = shadeColor(color, -18);
  return `--tile-c1:${light}; --tile-c2:${color}; --tile-c3:${dark}; -webkit-mask-image:url('./assets/icons/${icon}.svg'); mask-image:url('./assets/icons/${icon}.svg');`;
}
let currentBranchId = '';
let currentPageKey = 'overview';
let pendingSupplierPaymentId = ''; // يُعبَّى مؤقتًا لما نجي من صفحة "إشعارات مدينة" بزر "تسديد" مباشر لمورّد محدد
let pendingCustomerId = ''; // نفس الفكرة - من صفحة "إشعارات دائنة" لصفحة "مدفوعات العملاء" لعميل محدد
let pendingLedgerAccountId = ''; // من ميزان المراجعة (اضغط أي حساب) لصفحة "دفتر الأستاذ"
let pendingLedgerFilters = {}; // نفس فلاتر الفرع/الفترة المستخدمة بميزان المراجعة تنتقل معها
let pendingEmployeeId = ''; // من صفحة "الموظفون" (زر "فتح الملف") لصفحة "ملف الموظف"

// أسماء الصفحات بالعربي - مصدر مركزي وحيد، يُستخدم بشبكة الرئيسية وبمؤشر الصفحة الحالية بالشريط العلوي
// أيقونات الوحدات أصبحت ملفات SVG جاهزة داخل src/assets/icons/ (بدل التعريف داخل الكود)
// يُطبَّق لونها ديناميكيًا حسب لون كل تصنيف عبر خاصية CSS mask-image

const PAGE_LABELS = {
  overview: 'الرئيسية',
  profile: 'حسابي',
  warehouses: 'المخازن',
  products: 'المنتجات',
  inventory: 'المخزون',
  sales: 'فواتير المبيعات',
  salesHub: 'المبيعات',
  customers: 'إدارة العملاء',
  customerDebts: 'إشعارات دائنة',
  customerPayments: 'مدفوعات العملاء',
  salesSettings: 'إعدادات المبيعات',
  quotes: 'عروض الأسعار',
  returns: 'مرتجعات المبيعات',
  purchaseReturns: 'مرتجعات المشتريات',
  purchases: 'فواتير الشراء',
  purchasesHub: 'المشتريات',
  suppliers: 'إدارة الموردين',
  supplierDebts: 'إشعارات مدينة',
  supplierPayments: 'مدفوعات الموردين',
  purchaseSettings: 'إعدادات المشتريات',
  transfers: 'التحويلات بين الفروع',
  cashbox: 'الصندوق',
  financeHub: 'المالية',
  hrHub: 'الموظفون والرواتب',
  employees: 'الموظفون',
  employeeProfile: 'ملف الموظف',
  attendance: 'الحضور والانصراف',
  leaves: 'الإجازات',
  loans: 'السلف والقروض',
  bonuses: 'المكافآت والحوافز',
  penalties: 'العقوبات والخصومات',
  allowances: 'البدلات',
  overtime: 'العمل الإضافي',
  payrollRuns: 'مسير الرواتب',
  hrSettings: 'إعدادات الرواتب',
  bankAccounts: 'الخزائن والحسابات البنكية',
  receiptVouchers: 'سندات القبض',
  paymentVouchers: 'سندات الصرف',
  debtorCreditorAccounts: 'الحسابات المدينة والدائنة',
  financeSettings: 'إعدادات المالية',
  accountingPeriods: 'الفترات المحاسبية',
  expenses: 'المصروفات',
  approvals: 'طلبات الموافقة',
  accounts: 'دليل الحسابات',
  journal: 'القيود اليومية',
  reports: 'التقارير المالية',
  trialBalance: 'ميزان المراجعة',
  generalLedger: 'دفتر الأستاذ',
  incomeStatement: 'قائمة الدخل',
  balanceSheet: 'الميزانية العمومية',
  agingReport: 'أعمار الديون',
  notifications: 'الإشعارات',
  audit: 'سجل التدقيق',
  users: 'المستخدمون والصلاحيات',
};

function esc(v) {
  if (v === undefined || v === null) return '';
  return String(v).replace(/[&<>"']/g, (c) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  }[c]));
}

function fmtMoney(v) {
  if (v === undefined || v === null) return '—';
  return Number(v).toLocaleString('en-US');
}

// الكميات تُخزَّن كـDecimal(14,3) بالباك إند (يدعم كسور مستقبلاً) فتصل كـ"10.000" رغم إن كل
// كمياتنا الحالية أرقام صحيحة فقط - هذي الدالة تعرضها نظيفة بدون أصفار زائدة بكل جداول التطبيق
function fmtQty(v) {
  if (v === undefined || v === null) return '—';
  return Math.round(Number(v)).toLocaleString('en-US');
}

// أسباب إرجاع موحّدة (نطاق عام) - تُستخدم بجدولي أصناف مرتجع البيع والشراء، لكل صنف سبب مستقل
const RETURN_REASONS = ['بضاعة تالفة', 'غير مطابقة للمواصفات الفنية', 'بلد المنشأ', 'أخرى'];

function returnReasonCellHtml(idx, prefix) {
  return `
    <select class="${prefix}-item-reason" data-idx="${idx}">
      <option value="">— اختر —</option>
      ${RETURN_REASONS.map((r) => `<option value="${esc(r)}">${esc(r)}</option>`).join('')}
    </select>
    <input type="text" class="${prefix}-item-reason-custom" data-idx="${idx}" placeholder="اكتب السبب..." style="display:none;margin-top:5px;font-size:13.5px;padding:5px 8px;" />
  `;
}

function fmtDate(v) {
  if (!v) return '—';
  try {
    return new Date(v).toLocaleDateString('ar-IQ', { year: 'numeric', month: '2-digit', day: '2-digit' });
  } catch (_) {
    return v;
  }
}

// حالات النظام الفعلية (بالإنجليزية من الـ Backend) مع ترجمتها للعربية لعرضها بشكل جيّد
const STATUS_LABELS = {
  PENDING: 'معلّق', APPROVED: 'موافَق عليه', PREPARING: 'قيد التجهيز', SHIPPED: 'مشحون',
  RECEIVED: 'مستلم', REJECTED: 'مرفوض', CANCELLED: 'ملغي', DRAFT: 'مسودة',
  PAID: 'مدفوعة', UNPAID: 'غير مدفوعة', PARTIALLY_PAID: 'مدفوعة جزئيًا', CONFIRMED: 'مؤكَّد',
  SENT: 'مُرسَل', ACCEPTED: 'مقبول', EXPIRED: 'منتهي', CONVERTED: 'محوَّل لفاتورة',
};

function badge(status) {
  const cls = (status || '').toLowerCase();
  return `<span class="badge ${esc(cls)}">${esc(STATUS_LABELS[status] || status || '—')}</span>`;
}

function pageHeader(title, sub, backTo) {
  // العنوان (title) صار يظهر أصلاً بالشريط العلوي جنب زر "الرئيسية" - هنا نعرض الوصف التوضيحي فقط لتفادي التكرار
  // backTo (اختياري): {page, label} - لصفحات فرعية داخل لوحة مركزية (مثل صفحات المشتريات) تحتاج رجوع
  // للوحة الأم نفسها. الزر نفسه يظهر بالشريط العلوي (جنب زر الرئيسية مباشرة) لا داخل المحتوى - مكان
  // تنقّل موحّد واحد بدل تشتيته. navigateTo() يصفّره افتراضيًا لكل صفحة، وهذا الاستدعاء يفعّله عند الحاجة
  const hubBackBtn = document.getElementById('hubBackBtn');
  if (backTo && hubBackBtn) {
    hubBackBtn.style.display = 'flex';
    document.getElementById('hubBackLabel').textContent = backTo.label;
    hubBackBtn.onclick = () => window.Router.navigateTo(backTo.page);
  }
  return `<p class="page-sub" style="margin-top:0;">${esc(sub)}</p>`;
}

function noteBox(text) {
  return `<div class="note-box">${esc(text)}</div>`;
}

// ---------------- ذاكرة تخزين مؤقت لأسماء الفروع/الموردين/المستخدمين (لعرضها بدل الـ UUID الخام) ----------------

const nameCache = { branches: null, suppliers: null, users: null, products: null };

async function getProductsMap() {
  if (nameCache.products) return nameCache.products;
  try {
    const list = await window.API.apiRequest('/products');
    nameCache.products = Object.fromEntries(list.map((p) => [p.id, p.name]));
  } catch (_) {
    nameCache.products = {};
  }
  return nameCache.products;
}

// لوحة تفاصيل عائمة بسيطة (Modal) - تُضاف لـ document.body مباشرة (مستقلة عن content، تبقى سليمة
// بغض النظر عن أي إعادة رسم لصفحة الـ SPA)
// تنزيل ملف ثنائي (PDF) عبر رابط <a> مؤقت - الطريقة الموثوقة داخل Electron المعزول (sandbox)
async function downloadBlobFile(path, filename) {
  const blob = await window.API.apiRequestBlob(path);
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}

function showDetailModal(title, bodyHtml, theme) {
  const old = document.getElementById('detailModalOverlay');
  if (old) old.remove();
  const overlay = document.createElement('div');
  overlay.id = 'detailModalOverlay';
  overlay.style.cssText = 'position:fixed;inset:0;background:rgba(0,0,0,0.5);display:flex;align-items:center;justify-content:center;z-index:1000;';
  // "invoice" ثيم = رأس أسود/أصفر يحاكي تصميم فاتورة PDF - محصور برأس اللوحة فقط
  // (مو كل المحتوى) عشان يبقى منسجم مع وضع الفاتح/الداكن الحالي بالتطبيق
  const isInvoiceTheme = theme === 'invoice';
  const headerStyle = isInvoiceTheme
    ? 'background:#1A1A1A;margin:-24px -24px 16px;padding:18px 24px;border-radius:var(--radius) var(--radius) 0 0;border-bottom:3px solid #F5C518;'
    : 'margin-bottom:16px;';
  const titleStyle = isInvoiceTheme ? 'color:#F5C518;' : 'color:var(--text);';
  const closeBtnStyle = isInvoiceTheme ? 'background:#F5C518;color:#1A1A1A;border:none;font-weight:700;' : '';
  overlay.innerHTML = `
    <div class="card" style="max-width:640px;width:92%;max-height:82vh;overflow:auto;padding:24px;">
      <div style="display:flex;justify-content:space-between;align-items:center;${headerStyle}">
        <h3 style="margin:0;font-size:19px;font-weight:800;${titleStyle}">${title}</h3>
        <button type="button" class="btn btn-ghost" id="detailModalCloseBtn" style="padding:4px 10px;${closeBtnStyle}">✕</button>
      </div>
      ${bodyHtml}
    </div>
  `;
  document.body.appendChild(overlay);
  document.getElementById('detailModalCloseBtn').addEventListener('click', () => overlay.remove());
  overlay.addEventListener('click', (e) => { if (e.target === overlay) overlay.remove(); });
}

async function getBranchesMap() {
  if (nameCache.branches) return nameCache.branches;
  try {
    const list = await window.API.apiRequest('/branches');
    nameCache.branches = Object.fromEntries(list.map((b) => [b.id, b.name]));
  } catch (_) {
    nameCache.branches = {};
  }
  return nameCache.branches;
}

async function getSuppliersMap() {
  if (nameCache.suppliers) return nameCache.suppliers;
  try {
    const list = await window.API.apiRequest('/purchases/suppliers');
    nameCache.suppliers = Object.fromEntries(list.map((s) => [s.id, s.name]));
  } catch (_) {
    nameCache.suppliers = {};
  }
  return nameCache.suppliers;
}

async function getUsersMap() {
  if (nameCache.users) return nameCache.users;
  try {
    const list = await window.API.apiRequest('/users');
    nameCache.users = Object.fromEntries(list.map((u) => [u.id, u.full_name]));
  } catch (_) {
    nameCache.users = {};
  }
  return nameCache.users;
}

// جدول بيانات عام: يجلب من endpoint، يعرض أعمدة محددة، يعالج فشل الطلب برسالة واضحة بدل الانهيار.
// enrich: دالة اختيارية async(rows) تُنفَّذ بعد الجلب لتحميل بيانات مساعدة (أسماء فروع/موردين...) قبل الرسم.
async function renderTable({ endpoint, params, columns, emptyText, note, enrich }) {
  const wrapId = 'tbl-' + Math.random().toString(36).slice(2, 8);
  let html = '';
  if (note) html += noteBox(note);
  html += `<div class="table-wrap"><table class="data-table" id="${wrapId}">
    <thead><tr>${columns.map((c) => `<th>${esc(c.label)}</th>`).join('')}</tr></thead>
    <tbody><tr class="loading-row"><td colspan="${columns.length}">جارٍ التحميل...</td></tr></tbody>
  </table></div>`;

  setTimeout(async () => {
    const tbody = document.querySelector(`#${wrapId} tbody`);
    try {
      const data = await window.API.apiRequest(endpoint, { params });
      const rows = Array.isArray(data) ? data : (data.items || []);
      if (enrich) await enrich(rows);
      if (!rows.length) {
        tbody.innerHTML = `<tr class="loading-row"><td colspan="${columns.length}">${esc(emptyText || 'لا توجد بيانات')}</td></tr>`;
        return;
      }
      tbody.innerHTML = rows.map((row) => `<tr>${columns.map((c) => `<td>${c.render ? c.render(row) : esc(row[c.key])}</td>`).join('')}</tr>`).join('');
    } catch (err) {
      const msg = err.status === 404
        ? 'هذا المسار غير موجود على الخادم المتصل به — تحقق من إصدار الـ Backend'
        : (err.message || 'تعذّر الاتصال بالخادم');
      tbody.innerHTML = `<tr class="loading-row"><td colspan="${columns.length}">${esc(msg)}</td></tr>`;
    }
  }, 0);

  return html;
}

function branchParam() {
  return currentBranchId ? { branch_id: currentBranchId } : {};
}

function sumLines(entry, field) {
  return (entry.lines || []).reduce((acc, l) => acc + Number(l[field] || 0), 0);
}

// تفويض نقر واحد على مستوى حاوية المحتوى (بدل تسجيل مستمع جديد بكل زيارة صفحة) لتفادي تكرار المعالج
content.addEventListener('click', async (e) => {
  const resetBtn = e.target.closest('[data-reset-user]');
  if (resetBtn) {
    const userId = resetBtn.dataset.resetUser;
    const userName = resetBtn.dataset.resetName;
    const newPass = prompt(`كلمة المرور الجديدة لـ "${userName}" (6 أحرف على الأقل):`);
    if (!newPass) return;
    if (newPass.length < 6) {
      alert('كلمة المرور يجب أن تكون 6 أحرف على الأقل');
      return;
    }
    try {
      const res = await window.API.apiRequest(`/users/${userId}/reset-password`, {
        method: 'POST',
        body: { new_password: newPass },
      });
      alert(res.detail || 'تم إعادة تعيين كلمة المرور بنجاح');
    } catch (err) {
      alert(err.message || 'تعذّر إعادة تعيين كلمة المرور');
    }
    return;
  }

  const receiveBtn = e.target.closest('[data-receive-po]');
  if (receiveBtn) {
    if (!confirm('تأكيد استلام أمر الشراء؟ هذا سيزيد المخزون فعليًا ويُنشئ قيدًا محاسبيًا ولا يمكن التراجع عنه.')) return;
    receiveBtn.disabled = true;
    try {
      await window.API.apiRequest(`/purchases/orders/${receiveBtn.dataset.receivePo}/receive`, { method: 'POST' });
      pages.purchases();
    } catch (err) {
      alert(err.message || 'تعذّر استلام أمر الشراء');
      receiveBtn.disabled = false;
    }
    return;
  }

  const cancelPoBtn = e.target.closest('[data-cancel-po]');
  if (cancelPoBtn) {
    if (!confirm('تأكيد إلغاء أمر الشراء؟')) return;
    cancelPoBtn.disabled = true;
    try {
      await window.API.apiRequest(`/purchases/orders/${cancelPoBtn.dataset.cancelPo}/cancel`, { method: 'POST' });
      pages.purchases();
    } catch (err) {
      alert(err.message || 'تعذّر إلغاء أمر الشراء');
      cancelPoBtn.disabled = false;
    }
    return;
  }

  const printPoBtn = e.target.closest('[data-print-po]');
  if (printPoBtn) {
    const poNumber = printPoBtn.dataset.printPoNumber || 'أمر شراء';
    printPoBtn.disabled = true;
    printPoBtn.textContent = 'جارٍ التحميل...';
    try {
      await downloadBlobFile(`/purchases/orders/${printPoBtn.dataset.printPo}/pdf`, `${poNumber}.pdf`);
    } catch (err) {
      alert(err.message || 'تعذّر توليد ملف PDF');
    } finally {
      printPoBtn.disabled = false;
      printPoBtn.textContent = 'طباعة PDF';
    }
    return;
  }

  const viewPoBtn = e.target.closest('[data-view-po]');
  if (viewPoBtn) {
    try {
      const po = await window.API.apiRequest(`/purchases/orders/${viewPoBtn.dataset.viewPo}`);
      const productsMap = await getProductsMap();
      const supplierMap = await getSuppliersMap();
      const rows = po.items.map((it) => `
        <tr>
          <td>${esc(productsMap[it.product_id] || it.product_id)}${it.description ? `<div style="font-size:12.5px;color:var(--text-muted);">${esc(it.description)}</div>` : ''}</td>
          <td class="num" style="white-space:nowrap;">${fmtQty(it.quantity)}</td>
          <td class="num" style="white-space:nowrap;">${fmtMoney(it.unit_cost)}</td>
          <td class="num" style="white-space:nowrap;">${fmtMoney(it.total)}</td>
        </tr>
      `).join('');
      showDetailModal(`تفاصيل أمر الشراء ${esc(po.number)}`, `
        <div style="font-size:14.5px;color:var(--text-muted);margin-bottom:10px;">المورّد: ${esc(supplierMap[po.supplier_id] || '—')} | التاريخ: ${fmtDate(po.order_date)} | الحالة: ${badge(po.status)}</div>
        <div class="table-wrap"><table class="data-table" style="table-layout:fixed;width:100%;">
          <colgroup><col><col style="width:90px;"><col style="width:110px;"><col style="width:110px;"></colgroup>
          <thead><tr><th>الصنف</th><th>الكمية</th><th>سعر التكلفة</th><th>الإجمالي</th></tr></thead>
          <tbody>${rows}</tbody>
        </table></div>
        <div style="margin-top:14px;font-size:14.5px;color:var(--text-muted);line-height:1.8;">
          الإجمالي الفرعي: <span class="num">${fmtMoney(po.subtotal)}</span><br>
          الخصم: <span class="num">${fmtMoney(po.discount)}</span><br>
          الشحن: <span class="num">${fmtMoney(po.shipping)}</span><br>
          الإجمالي الكلي: <strong class="num">${fmtMoney(po.total)}</strong><br>
          ${po.note ? `الملاحظات: ${esc(po.note)}` : ''}
        </div>
        <button type="button" class="btn btn-primary" data-print-po="${esc(po.id)}" data-print-po-number="${esc(po.number)}" style="margin-top:14px;">طباعة PDF</button>
      `);
      // نفس درس فاتورة البيع: زر داخل اللوحة العائمة خارج حاوية content، فيحتاج مستمع مباشر
      const printBtnInModal = document.querySelector('#detailModalOverlay [data-print-po]');
      if (printBtnInModal) {
        printBtnInModal.addEventListener('click', async () => {
          printBtnInModal.disabled = true;
          printBtnInModal.textContent = 'جارٍ التحميل...';
          try {
            await downloadBlobFile(`/purchases/orders/${po.id}/pdf`, `${po.number}.pdf`);
          } catch (err) {
            alert(err.message || 'تعذّر توليد ملف PDF');
          } finally {
            printBtnInModal.disabled = false;
            printBtnInModal.textContent = 'طباعة PDF';
          }
        });
      }
    } catch (err) {
      alert(err.message || 'تعذّر جلب تفاصيل أمر الشراء');
    }
    return;
  }

  const paySupplierBtn = e.target.closest('[data-pay-supplier]');
  if (paySupplierBtn) {
    pendingSupplierPaymentId = paySupplierBtn.dataset.paySupplier;
    window.Router.navigateTo('supplierPayments');
    return;
  }

  const viewCustomerInvoicesBtn = e.target.closest('[data-view-customer-invoices]');
  if (viewCustomerInvoicesBtn) {
    pendingCustomerId = viewCustomerInvoicesBtn.dataset.viewCustomerInvoices;
    window.Router.navigateTo('customerPayments');
    return;
  }

  const viewSupplierBtn = e.target.closest('[data-view-supplier]');
  if (viewSupplierBtn) {
    try {
      const payments = await window.API.apiRequest(`/purchases/suppliers/${viewSupplierBtn.dataset.viewSupplier}/payments`);
      const rows = payments.map((p) => `
        <tr>
          <td>${fmtDate(p.paid_at)}</td>
          <td>${p.payment_method === 'CASH' ? 'نقدي' : p.payment_method === 'BANK_TRANSFER' ? 'حوالة بنكية' : p.payment_method}</td>
          <td class="num" style="white-space:nowrap;">${fmtMoney(p.amount)}</td>
          <td>${esc(p.note || '—')}</td>
        </tr>
      `).join('');
      showDetailModal(`سجل دفعات — ${esc(viewSupplierBtn.dataset.supplierName)}`, `
        <div class="table-wrap"><table class="data-table">
          <thead><tr><th>التاريخ</th><th>طريقة الدفع</th><th>المبلغ</th><th>ملاحظات</th></tr></thead>
          <tbody>${rows.length ? rows : '<tr><td colspan="4" class="loading-row">لا توجد دفعات مسجّلة بعد</td></tr>'}</tbody>
        </table></div>
      `);
    } catch (err) {
      alert(err.message || 'تعذّر جلب سجل الدفعات');
    }
    return;
  }

  const journalBtn = e.target.closest('[data-view-journal-lines]');
  if (journalBtn) {
    let lines = [];
    try {
      lines = JSON.parse(journalBtn.dataset.viewJournalLines);
    } catch (_) {
      lines = [];
    }
    const rows = lines.map((l) => `
      <tr>
        <td>${esc(l.account_code)}</td>
        <td>${esc(l.account_name)}</td>
        <td class="num" style="white-space:nowrap;">${l.debit > 0 ? fmtMoney(l.debit) : '—'}</td>
        <td class="num" style="white-space:nowrap;">${l.credit > 0 ? fmtMoney(l.credit) : '—'}</td>
      </tr>
    `).join('');
    showDetailModal(`سطور القيد — ${esc(journalBtn.dataset.journalMemo || '')}`, `
      <div class="table-wrap"><table class="data-table" style="table-layout:fixed;width:100%;">
        <colgroup><col style="width:90px;"><col><col style="width:100px;"><col style="width:100px;"></colgroup>
        <thead><tr><th>رمز الحساب</th><th>اسم الحساب</th><th>مدين</th><th>دائن</th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>
    `);
    return;
  }

  const printBtn = e.target.closest('[data-print-invoice]');
  if (printBtn) {
    const invoiceId = printBtn.dataset.printInvoice;
    const invoiceNumber = printBtn.dataset.printNumber || 'فاتورة';
    printBtn.disabled = true;
    printBtn.textContent = 'جارٍ التحميل...';
    try {
      await downloadBlobFile(`/sales/invoices/${invoiceId}/pdf`, `${invoiceNumber}.pdf`);
    } catch (err) {
      alert(err.message || 'تعذّر توليد ملف PDF');
    } finally {
      printBtn.disabled = false;
      printBtn.textContent = 'طباعة PDF';
    }
    return;
  }

  const invoiceBtn = e.target.closest('[data-view-invoice]');
  if (invoiceBtn) {
    try {
      const invoiceId = invoiceBtn.dataset.viewInvoice;
      const invoice = await window.API.apiRequest(`/sales/invoices/${invoiceId}`);
      const productsMap = await getProductsMap();
      const rows = invoice.items.map((it) => `
        <tr>
          <td>${esc(productsMap[it.product_id] || it.product_id)}${it.description ? `<div style="font-size:12.5px;color:var(--text-muted);">${esc(it.description)}</div>` : ''}</td>
          <td class="num" style="white-space:nowrap;">${fmtQty(it.quantity)}</td>
          <td class="num" style="white-space:nowrap;">${fmtMoney(it.unit_price)}</td>
          <td class="num" style="white-space:nowrap;">${Number(it.discount_percent) > 0 ? `${it.discount_percent}%` : '—'}</td>
          <td class="num" style="white-space:nowrap;">${Number(it.tax_rate) > 0 ? `${it.tax_rate}%` : '—'}</td>
          <td class="num" style="white-space:nowrap;">${fmtMoney(it.total)}</td>
        </tr>
      `).join('');

      // نجيب مرتجعات هذي الفاتورة تحديدًا (إن وُجدت) لعرضها بنفس اللوحة
      let returnsHtml = '';
      try {
        const relatedReturns = await window.API.apiRequest('/sales/returns', { params: { invoice_id: invoiceId } });
        if (relatedReturns.length) {
          const returnRows = relatedReturns.map((r) => `
            <tr>
              <td>${esc(r.number)}</td>
              <td>${fmtDate(r.created_at)}</td>
              <td class="num" style="white-space:nowrap;">${fmtMoney(r.total)}</td>
              <td>${badge(r.status)}</td>
            </tr>
          `).join('');
          returnsHtml = `
            <h4 style="margin:18px 0 8px;font-size:14.5px;color:var(--text-muted);">مرتجعات مرتبطة بهذه الفاتورة</h4>
            <div class="table-wrap"><table class="data-table">
              <thead><tr><th>رقم المرتجع</th><th>التاريخ</th><th>الإجمالي</th><th>الحالة</th></tr></thead>
              <tbody>${returnRows}</tbody>
            </table></div>
          `;
        }
      } catch (_) {
        // تجاهل بصمت - عرض تفاصيل الفاتورة أهم من عرض مرتجعاتها
      }

      // سجل الدفعات + المبلغ المتبقي - قلب طلب التسديد
      const remaining = Number(invoice.total) - Number(invoice.paid_amount);
      let paymentsHtml = '';
      try {
        const payments = await window.API.apiRequest(`/sales/invoices/${invoiceId}/payments`);
        if (payments.length) {
          const paymentRows = payments.map((p) => `
            <tr>
              <td>${fmtDate(p.paid_at)}</td>
              <td>${p.payment_method === 'CASH' ? 'نقدي' : p.payment_method === 'BANK_TRANSFER' ? 'حوالة بنكية' : p.payment_method}</td>
              <td class="num" style="white-space:nowrap;">${fmtMoney(p.amount)}</td>
            </tr>
          `).join('');
          paymentsHtml = `
            <h4 style="margin:18px 0 8px;font-size:14.5px;color:var(--text-muted);">سجل الدفعات</h4>
            <div class="table-wrap"><table class="data-table">
              <thead><tr><th>التاريخ</th><th>طريقة الدفع</th><th>المبلغ</th></tr></thead>
              <tbody>${paymentRows}</tbody>
            </table></div>
          `;
        }
      } catch (_) {
        // تجاهل بصمت
      }

      const paymentFormHtml = remaining > 0 ? `
        <div class="card" style="padding:16px;margin-top:16px;background:var(--surface-2);">
          <h4 style="margin:0 0 12px;font-size:14.5px;">تسجيل دفعة جديدة</h4>
          <div style="display:grid;grid-template-columns:1fr 1fr auto;gap:10px;align-items:end;">
            <div class="field">
              <label>المبلغ (دينار)</label>
              <input type="number" id="ipAmount" min="1" max="${Math.round(remaining)}" step="1" value="${Math.round(remaining)}" />
            </div>
            <div class="field">
              <label>طريقة الدفع</label>
              <select id="ipMethod">
                <option value="CASH">نقدي</option>
                <option value="BANK_TRANSFER">حوالة بنكية</option>
              </select>
            </div>
            <button type="button" class="btn btn-primary" id="ipSaveBtn" style="padding:10px 18px;">تسديد</button>
          </div>
          <div id="ipMsg" style="font-size:14.5px;margin-top:8px;"></div>
        </div>
      ` : '';

      showDetailModal(`تفاصيل الفاتورة ${esc(invoice.number)}`, `
        <div style="font-size:14.5px;color:var(--text-muted);margin-bottom:10px;">
          تاريخ الفاتورة: ${fmtDate(invoice.issue_date)}${invoice.due_date ? ` | تاريخ الاستحقاق: ${fmtDate(invoice.due_date)}` : ''}${invoice.currency === 'USD' ? ` | العملة: دولار أمريكي (سعر الصرف: ${fmtMoney(invoice.exchange_rate)} د.ع)` : ''}
        </div>
        <div class="table-wrap"><table class="data-table" style="table-layout:fixed;width:100%;">
          <colgroup><col><col style="width:80px;"><col style="width:100px;"><col style="width:70px;"><col style="width:70px;"><col style="width:100px;"></colgroup>
          <thead><tr><th>الصنف</th><th>الكمية</th><th>سعر الوحدة</th><th>الخصم</th><th>الضريبة</th><th>الإجمالي</th></tr></thead>
          <tbody>${rows}</tbody>
        </table></div>
        <div style="margin-top:14px;font-size:14.5px;color:var(--text-muted);line-height:1.8;">
          الإجمالي الفرعي: <span class="num">${fmtMoney(invoice.subtotal)}</span><br>
          الضريبة: <span class="num">${fmtMoney(invoice.tax_total)}</span><br>
          الخصم الإضافي: <span class="num">${fmtMoney(invoice.discount)}</span><br>
          الإجمالي الكلي: <strong class="num">${fmtMoney(invoice.total)}</strong><br>
          المدفوع: <span class="num" style="color:var(--success);">${fmtMoney(invoice.paid_amount)}</span><br>
          المتبقي: <strong class="num" style="color:${remaining > 0 ? 'var(--danger)' : 'var(--success)'};">${fmtMoney(remaining)}</strong>
          ${invoice.notes ? `<br>ملاحظات: ${esc(invoice.notes)}` : ''}
        </div>
        <button type="button" class="btn btn-primary" data-print-invoice="${esc(invoice.id)}" data-print-number="${esc(invoice.number)}" style="margin-top:14px;">طباعة PDF</button>
        ${paymentFormHtml}
        ${paymentsHtml}
        ${returnsHtml}
      `, 'invoice');

      // زر الطباعة وزر التسديد جوّه اللوحة العائمة خارج حاوية content (مضافة لـdocument.body مباشرة
      // بـshowDetailModal) - مستمع النقر المفوَّض على content ما يوصلهم، فنربط مستمعين مباشرين هنا
      const printBtnInModal = document.querySelector('#detailModalOverlay [data-print-invoice]');
      if (printBtnInModal) {
        printBtnInModal.addEventListener('click', async () => {
          printBtnInModal.disabled = true;
          printBtnInModal.textContent = 'جارٍ التحميل...';
          try {
            await downloadBlobFile(`/sales/invoices/${invoice.id}/pdf`, `${invoice.number}.pdf`);
          } catch (err) {
            alert(err.message || 'تعذّر توليد ملف PDF');
          } finally {
            printBtnInModal.disabled = false;
            printBtnInModal.textContent = 'طباعة PDF';
          }
        });
      }

      const ipSaveBtn = document.getElementById('ipSaveBtn');
      if (ipSaveBtn) {
        ipSaveBtn.addEventListener('click', async () => {
          const msg = document.getElementById('ipMsg');
          msg.textContent = '';
          msg.style.color = '';

          const amount = document.getElementById('ipAmount').value;
          if (!amount || Number(amount) <= 0 || !Number.isInteger(Number(amount))) {
            msg.textContent = 'المبلغ يجب أن يكون رقمًا صحيحًا أكبر من صفر';
            msg.style.color = 'var(--danger)';
            return;
          }
          if (Number(amount) > remaining) {
            msg.textContent = `المبلغ يتجاوز المتبقي (${fmtMoney(remaining)} د.ع)`;
            msg.style.color = 'var(--danger)';
            return;
          }

          ipSaveBtn.disabled = true;
          try {
            await window.API.apiRequest(`/sales/invoices/${invoice.id}/payments`, {
              method: 'POST',
              body: { amount: Number(amount), payment_method: document.getElementById('ipMethod').value },
            });
            msg.textContent = 'تم تسجيل الدفعة بنجاح';
            msg.style.color = 'var(--success)';
            setTimeout(() => invoiceBtn.click(), 700); // إعادة فتح نفس اللوحة لتحديث الأرقام والسجل
          } catch (err) {
            msg.textContent = err.message || 'تعذّر تسجيل الدفعة';
            msg.style.color = 'var(--danger)';
            ipSaveBtn.disabled = false;
          }
        });
      }
    } catch (err) {
      alert(err.message || 'تعذّر جلب تفاصيل الفاتورة');
    }
    return;
  }

  const returnBtn = e.target.closest('[data-view-return]');
  if (returnBtn) {
    const kind = returnBtn.dataset.returnKind; // 'sales' أو 'purchases'
    try {
      const ret = await window.API.apiRequest(`/${kind}/returns/${returnBtn.dataset.viewReturn}`);
      const productsMap = await getProductsMap();
      const rows = ret.items.map((it) => `
        <tr>
          <td>${esc(productsMap[it.product_id] || it.product_id)}</td>
          <td class="num" style="white-space:nowrap;">${fmtQty(it.quantity)}</td>
          <td class="num" style="white-space:nowrap;">${fmtMoney(it.unit_price ?? it.unit_cost)}</td>
          <td class="num" style="white-space:nowrap;">${fmtMoney(it.total)}</td>
        </tr>
      `).join('');
      showDetailModal(`تفاصيل المرتجع ${esc(ret.number)}`, `
        <div class="table-wrap"><table class="data-table" style="table-layout:fixed;width:100%;">
          <colgroup><col><col style="width:90px;"><col style="width:110px;"><col style="width:110px;"></colgroup>
          <thead><tr><th>الصنف</th><th>الكمية</th><th>سعر الوحدة</th><th>الإجمالي</th></tr></thead>
          <tbody>${rows}</tbody>
        </table></div>
        <div style="margin-top:14px;font-size:14.5px;color:var(--text-muted);line-height:1.8;">
          السبب: ${esc(ret.reason || '—')}<br>
          الإجمالي: <strong class="num">${fmtMoney(ret.total)}</strong>
        </div>
      `);
    } catch (err) {
      alert(err.message || 'تعذّر جلب تفاصيل المرتجع');
    }
    return;
  }
});

// ---------------- الصفحات ----------------

const pages = {
  async overview() {
    // شبكة أيقونات إطلاق سريع لكل وحدات النظام - مرجع تصميمي طلبه المستخدم (نمط Frappe/ERPNext)
    const tiles = [
      { page: 'salesHub', label: 'المبيعات', color: '#2563EB', icon: 'cart' },
      { page: 'purchasesHub', label: 'المشتريات', color: '#2563EB', icon: 'bag' },
      { page: 'inventory', label: 'المخزون', color: '#2563EB', icon: 'box' },
      { page: 'warehouses', label: 'المخازن', color: '#2563EB', icon: 'warehouse' },
      { page: 'products', label: 'المنتجات', color: '#2563EB', icon: 'tag' },
      { page: 'transfers', label: 'التحويلات', color: '#2563EB', icon: 'swap' },
      { page: 'quotes', label: 'عروض الأسعار', color: '#0F9B8E', icon: 'doc' },
      { page: 'returns', label: 'مرتجعات المبيعات', color: '#0F9B8E', icon: 'undo' },
      { page: 'financeHub', label: 'المالية', color: '#0F9B8E', icon: 'wallet' },
      { page: 'hrHub', label: 'الموظفون والرواتب', color: '#7C3AED', icon: 'users' },
      { page: 'approvals', label: 'طلبات الموافقة', color: '#0F9B8E', icon: 'check' },
      { page: 'accounts', label: 'دليل الحسابات', color: '#16A34A', icon: 'book' },
      { page: 'journal', label: 'القيود اليومية', color: '#16A34A', icon: 'notebook' },
      { page: 'reports', label: 'التقارير المالية', color: '#16A34A', icon: 'chart' },
      { page: 'users', label: 'المستخدمون', color: '#475569', icon: 'users' },
      { page: 'audit', label: 'سجل التدقيق', color: '#475569', icon: 'clock' },
      { page: 'notifications', label: 'الإشعارات', color: '#475569', icon: 'bell' },
      { page: 'profile', label: 'حسابي', color: '#475569', icon: 'user' },
    ];

    const tilesHtml = tiles.map((t) => `
      <button type="button" class="home-tile" data-page="${t.page}">
        <span class="home-tile-icon" style="${tileIconStyle(t.color, t.icon)}"></span>
        <span class="home-tile-label">${esc(t.label)}</span>
      </button>
    `).join('');

    content.innerHTML = `
      <div class="home-header">
        <h1>مرحبًا بك في الدقة</h1>
        <p>اختر وحدة للبدء</p>
      </div>
      <div class="home-launcher">
        <div class="home-tiles-grid">${tilesHtml}</div>
      </div>

      <div class="kpi-grid" style="margin-top:28px;">
        <div class="card kpi-card"><span class="label">مبيعات اليوم</span><span class="value num" id="kpiSales">—</span></div>
        <div class="card kpi-card"><span class="label">رصيد الصندوق</span><span class="value num" id="kpiCash">—</span></div>
        <div class="card kpi-card"><span class="label">طلبات موافقة معلّقة</span><span class="value num" id="kpiApprovals">—</span></div>
        <div class="card kpi-card"><span class="label">تنبيهات مخزون منخفض</span><span class="value num" id="kpiStockAlerts">—</span></div>
      </div>
    `;
    loadKpi('/dashboard/kpi/today-sales', 'kpiSales', (d) => fmtMoney(d.total_sales) + ' د.ع', branchParam());
    loadKpi('/cashbox/balance', 'kpiCash', (d) => fmtMoney((d || []).reduce((a, c) => a + Number(c.balance || 0), 0)) + ' د.ع', branchParam());
    loadKpi('/approvals', 'kpiApprovals', (d) => (d || []).length, { status: 'PENDING', ...branchParam() });
    loadKpi('/inventory/alerts', 'kpiStockAlerts', (d) => (d || []).length, branchParam());

    // كل بطاقة تنقّل لنفس صفحتها بالقائمة الجانبية (وتحدّث حالة "التفعيل" فيها) - بدون تكرار منطق التنقل
    document.querySelectorAll('.home-tile').forEach((tile) => {
      tile.addEventListener('click', () => window.Router.navigateTo(tile.dataset.page));
    });
  },

  async accounts() {
    content.innerHTML = pageHeader('دليل الحسابات', 'الدليل المحاسبي الموحّد للشركة — مفلتر بالفرع المختار أعلاه إن وُجد (الإدارة المركزية فقط)', { page: 'financeHub', label: 'المالية' });
    content.innerHTML += await renderTable({
      endpoint: '/accounting/accounts',
      params: branchParam(),
      emptyText: 'لا توجد حسابات — تأكد من تشغيل seed.py',
      columns: [
        { label: 'الرمز', key: 'code' },
        { label: 'اسم الحساب', key: 'name' },
        { label: 'النوع', key: 'type' },
        { label: 'الرصيد', render: (r) => `<span class="num">${fmtMoney(r.balance)}</span>` },
      ],
    });
  },

  async journal() {
    content.innerHTML = pageHeader('القيود اليومية', 'قيود محاسبية متوازنة، تُنشأ تلقائيًا من الفواتير والمشتريات أو يدويًا', { page: 'financeHub', label: 'المالية' });
    content.innerHTML += await renderTable({
      endpoint: '/accounting/journal-entries',
      params: branchParam(),
      emptyText: 'لا توجد قيود',
      columns: [
        { label: 'التاريخ', render: (r) => fmtDate(r.date) },
        { label: 'الوصف', key: 'memo' },
        { label: 'عدد السطور', render: (r) => (r.lines || []).length },
        { label: 'مدين', render: (r) => `<span class="num">${fmtMoney(sumLines(r, 'debit'))}</span>` },
        { label: 'دائن', render: (r) => `<span class="num">${fmtMoney(sumLines(r, 'credit'))}</span>` },
        { label: '', render: (r) => `<button class="btn btn-ghost" data-view-journal-lines="${esc(JSON.stringify(r.lines || []))}" data-journal-memo="${esc(r.memo || '')}" style="padding:4px 10px;font-size:13.5px;">عرض السطور</button>` },
      ],
    });
  },

  async sales() {
    content.innerHTML = pageHeader('فواتير المبيعات', 'الفواتير تخصم المخزون تلقائيًا وتُنشئ قيدًا محاسبيًا مقابلًا. خصم أعلى من 10% يتطلب موافقة.', { page: 'salesHub', label: 'المبيعات' });

    let branchesList = [];
    let productsList = [];
    let customersList = [];
    try {
      branchesList = await window.API.apiRequest('/branches');
    } catch (_) {
      branchesList = [];
    }
    try {
      productsList = await window.API.apiRequest('/products');
    } catch (_) {
      productsList = [];
    }
    try {
      customersList = await window.API.apiRequest('/customers');
    } catch (_) {
      customersList = [];
    }

    const invoicesTableHtml = await renderTable({
      endpoint: '/sales/invoices',
      params: branchParam(),
      emptyText: 'لا توجد فواتير',
      columns: [
        { label: 'رقم الفاتورة', key: 'number' },
        { label: 'التاريخ', render: (r) => fmtDate(r.issue_date) },
        { label: 'العميل', render: (r) => esc((nameCache.customers || {})[r.customer_id] || '—') },
        { label: 'طريقة الدفع', render: (r) => (r.payment_method === 'CREDIT' ? 'آجل' : 'نقدي') },
        { label: 'الإجمالي', render: (r) => `<span class="num">${fmtMoney(r.total)}</span>` },
        { label: 'المدفوع', render: (r) => `<span class="num">${fmtMoney(r.paid_amount)}</span>` },
        { label: 'الحالة', render: (r) => badge(r.status) },
        { label: '', render: (r) => `<button class="btn btn-ghost" data-view-invoice="${esc(r.id)}" style="padding:4px 10px;font-size:13.5px;">عرض التفاصيل</button> <button class="btn btn-ghost" data-print-invoice="${esc(r.id)}" data-print-number="${esc(r.number)}" style="padding:4px 10px;font-size:13.5px;">طباعة PDF</button>` },
      ],
      enrich: async () => {
        nameCache.customers = Object.fromEntries(customersList.map((c) => [c.id, c.name]));
      },
    });

    content.insertAdjacentHTML('beforeend', `
      <div style="display:grid;grid-template-columns:2fr 1fr;gap:20px;align-items:start;margin-bottom:20px;">
        <div class="card" style="padding:24px;">
          <h3 style="margin:0 0 18px;font-size:17px;">بيانات الفاتورة</h3>
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:20px 28px;margin-bottom:18px;">
            <div class="field">
              <label>الفرع</label>
              <select id="ivBranch">
                <option value="">— اختر الفرع —</option>
                ${branchesList.map((b) => `<option value="${esc(b.id)}">${esc(b.name)}</option>`).join('')}
              </select>
            </div>
            <div class="field">
              <label>المخزن</label>
              <select id="ivWarehouse" disabled>
                <option value="">— اختر الفرع أولاً —</option>
              </select>
            </div>
            <div class="field">
              <label>طريقة الدفع</label>
              <select id="ivPaymentMethod">
                <option value="CASH">نقدي (يُسدَّد فورًا بالكامل)</option>
                <option value="CREDIT">آجل (يُسجَّل كذمة على العميل)</option>
              </select>
            </div>
            <div class="field" style="position:relative;">
              <label>العميل (اختياري — اكتب للبحث)</label>
              <input type="text" id="ivCustomerSearch" placeholder="اكتب اسم العميل للبحث..." autocomplete="off" />
              <input type="hidden" id="ivCustomerId" />
              <div id="ivCustomerSuggestions" style="display:none;position:absolute;top:calc(100% + 4px);right:0;left:0;z-index:80;background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);max-height:230px;overflow:auto;box-shadow:var(--shadow);"></div>
              <button type="button" id="ivToggleNewCustomer" class="btn btn-ghost" style="align-self:flex-start;margin-top:8px;padding:5px 12px;font-size:13.5px;">+ العميل غير موجود؟ خيارات متقدمة لإضافته</button>
            </div>
            <div class="field">
              <label>تاريخ الفاتورة</label>
              <input type="date" id="ivIssueDate" value="${new Date().toISOString().slice(0, 10)}" />
            </div>
            <div class="field" id="ivDueDateField" style="display:none;">
              <label>تاريخ الاستحقاق (للآجل)</label>
              <input type="date" id="ivDueDate" />
            </div>
            <div class="field">
              <label>العملة (وصفية على الفاتورة فقط - الحسابات الداخلية تبقى بالدينار)</label>
              <select id="ivCurrency">
                <option value="IQD">دينار عراقي (IQD)</option>
                <option value="USD">دولار أمريكي (USD)</option>
              </select>
            </div>
            <div class="field" id="ivExchangeRateField" style="display:none;">
              <label>سعر الصرف (1 دولار = ؟ دينار)</label>
              <input type="number" id="ivExchangeRate" min="1" step="1" value="1310" />
            </div>
          </div>

          <div id="ivNewCustomerPanel" style="display:none;background:var(--surface-2);border-radius:var(--radius);padding:16px;margin-bottom:18px;">
            <h4 style="margin:0 0 12px;font-size:14.5px;color:var(--text-muted);">بيانات العميل الجديد</h4>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;">
              <div class="field">
                <label>الاسم *</label>
                <input type="text" id="ivNewCustomerName" />
              </div>
              <div class="field">
                <label>الهاتف</label>
                <input type="text" id="ivNewCustomerPhone" />
              </div>
              <div class="field">
                <label>العنوان</label>
                <input type="text" id="ivNewCustomerAddress" />
              </div>
              <div class="field">
                <label>المحافظة</label>
                <input type="text" id="ivNewCustomerGovernorate" />
              </div>
              <div class="field">
                <label>سقف الائتمان (اختياري، دينار)</label>
                <input type="number" id="ivNewCustomerCreditLimit" min="0" step="1" value="0" />
              </div>
              <div class="field">
                <label>ملاحظات</label>
                <input type="text" id="ivNewCustomerNotes" />
              </div>
            </div>
          </div>

          <div class="field" style="margin-bottom:6px;">
            <label style="display:flex;justify-content:space-between;align-items:center;">
              <span>الأصناف</span>
              <span id="ivItemsCount" style="font-weight:400;color:var(--text-muted);font-size:13.5px;">0 صنف</span>
            </label>
            <div id="ivItemsHeaderRow" style="display:grid;grid-template-columns:28px 2fr 0.8fr 0.9fr 0.7fr 0.7fr 1fr auto;gap:8px;padding:0 2px 6px;">
              <span></span>
              <span style="font-size:14.5px;color:var(--text);font-weight:700;">الصنف</span>
              <span style="font-size:14.5px;color:var(--text);font-weight:700;text-align:center;">الكمية</span>
              <span style="font-size:14.5px;color:var(--text);font-weight:700;text-align:center;">سعر الوحدة</span>
              <span style="font-size:14.5px;color:var(--text);font-weight:700;text-align:center;">الخصم %</span>
              <span style="font-size:14.5px;color:var(--text);font-weight:700;text-align:center;">الضريبة %</span>
              <span style="font-size:14.5px;color:var(--text);font-weight:700;text-align:center;">المجموع</span>
              <span></span>
            </div>
            <div id="ivItemsContainer"></div>
            <button type="button" class="btn btn-ghost" id="ivAddItemBtn" style="align-self:flex-start;padding:6px 14px;font-size:14.5px;">+ إضافة صنف</button>
          </div>

          <div style="display:grid;grid-template-columns:1fr 2fr;gap:20px;margin-top:16px;">
            <div class="field">
              <label>الخصم الإجمالي الإضافي (اختياري، دينار)</label>
              <input type="number" id="ivDiscount" min="0" step="1" value="0" />
            </div>
            <div class="field">
              <label>ملاحظات الفاتورة (اختياري)</label>
              <input type="text" id="ivNotes" placeholder="تظهر بملف PDF..." />
            </div>
          </div>

          <div id="newInvoiceMsg" style="font-size:14.5px;margin-top:14px;"></div>
          <button type="button" class="btn btn-primary" id="newInvoiceSaveBtn" style="margin-top:10px;">إنشاء الفاتورة</button>
        </div>

        <div class="card" style="padding:24px;position:sticky;top:0;">
          <div style="text-align:center;padding-bottom:18px;border-bottom:1px solid var(--border);margin-bottom:16px;">
            <div style="font-size:14px;color:var(--text-muted);margin-bottom:6px;">المبلغ الإجمالي</div>
            <div id="ivGrandTotal" class="num" style="font-size:33.5px;font-weight:800;color:var(--accent);">0</div>
            <div style="font-size:13.5px;color:var(--text-muted);">دينار عراقي</div>
          </div>
          <div style="display:flex;flex-direction:column;gap:11px;font-size:15px;">
            <div style="display:flex;justify-content:space-between;">
              <span style="color:var(--text-muted);">إجمالي الأصناف</span>
              <span class="num" id="ivSummarySubtotal">0</span>
            </div>
            <div style="display:flex;justify-content:space-between;">
              <span style="color:var(--text-muted);">إجمالي الخصم (الأصناف + الإضافي)</span>
              <span class="num" id="ivSummaryDiscount" style="color:var(--danger);">0</span>
            </div>
            <div style="display:flex;justify-content:space-between;">
              <span style="color:var(--text-muted);">الضريبة</span>
              <span class="num" id="ivSummaryTax">0</span>
            </div>
          </div>
        </div>
      </div>
    `);

    // خانة "تاريخ الاستحقاق" تظهر فقط لو الدفع آجل - ما فيها معنى مع فاتورة نقدية مسدَّدة فورًا
    document.getElementById('ivPaymentMethod').addEventListener('change', (e) => {
      document.getElementById('ivDueDateField').style.display = e.target.value === 'CREDIT' ? 'flex' : 'none';
    });

    // سعر الصرف يظهر فقط لو العملة دولار - ما فيه معنى له مع الدينار (سعر الصرف = 1 دومًا)
    document.getElementById('ivCurrency').addEventListener('change', (e) => {
      document.getElementById('ivExchangeRateField').style.display = e.target.value === 'USD' ? 'flex' : 'none';
    });

    // بحث كتابي عن العميل (نفس نمط بحث الأصناف بصفحة المشتريات) - يعرض أقرب 8 مطابقات فور الكتابة
    const ivCustomerSearchInput = document.getElementById('ivCustomerSearch');
    const ivCustomerSuggestions = document.getElementById('ivCustomerSuggestions');
    ivCustomerSearchInput.addEventListener('input', () => {
      const q = ivCustomerSearchInput.value.trim().toLowerCase();
      document.getElementById('ivCustomerId').value = '';
      if (!q) {
        ivCustomerSuggestions.style.display = 'none';
        return;
      }
      const matches = customersList.filter((c) => c.name.toLowerCase().includes(q)).slice(0, 8);
      if (!matches.length) {
        ivCustomerSuggestions.innerHTML = `<div style="padding:10px 12px;font-size:14.5px;color:var(--text-muted);">ما فيه عميل مطابق - جرّب "خيارات متقدمة لإضافته" تحت</div>`;
        ivCustomerSuggestions.style.display = 'block';
        return;
      }
      ivCustomerSuggestions.innerHTML = matches.map((c) => `
        <div class="po-item-suggestion" data-customer-id="${esc(c.id)}" data-customer-name="${esc(c.name)}" style="padding:9px 12px;cursor:pointer;border-bottom:1px solid var(--border);font-size:14.5px;">
          ${esc(c.name)}${c.phone ? ` <span style="color:var(--text-muted);">— ${esc(c.phone)}</span>` : ''}
        </div>
      `).join('');
      ivCustomerSuggestions.style.display = 'block';
    });
    ivCustomerSuggestions.addEventListener('click', (e) => {
      const item = e.target.closest('.po-item-suggestion');
      if (!item) return;
      ivCustomerSearchInput.value = item.dataset.customerName;
      document.getElementById('ivCustomerId').value = item.dataset.customerId;
      ivCustomerSuggestions.style.display = 'none';
    });
    ivCustomerSearchInput.addEventListener('focusout', () => {
      setTimeout(() => { ivCustomerSuggestions.style.display = 'none'; }, 150);
    });

    document.getElementById('ivToggleNewCustomer').addEventListener('click', () => {
      const panel = document.getElementById('ivNewCustomerPanel');
      panel.style.display = panel.style.display === 'none' ? 'block' : 'none';
    });

    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:14px 20px;margin-bottom:16px;">
        <div style="display:grid;grid-template-columns:repeat(auto-fit, minmax(180px, 1fr));gap:14px;margin-bottom:10px;">
          <div class="field">
            <label>رقم الفاتورة</label>
            <input type="text" id="invoiceSearchInput" placeholder="مثلاً: INV-BAG-2026-0007" />
          </div>
          <div class="field">
            <label>اسم العميل</label>
            <input type="text" id="invoiceSearchCustomer" placeholder="مثلاً: أحمد" />
          </div>
          <div class="field">
            <label>من تاريخ</label>
            <input type="date" id="invoiceSearchDateFrom" />
          </div>
          <div class="field">
            <label>إلى تاريخ</label>
            <input type="date" id="invoiceSearchDateTo" />
          </div>
          <div class="field">
            <label>أقل مبلغ</label>
            <input type="number" id="invoiceSearchAmountMin" min="0" step="1" />
          </div>
          <div class="field">
            <label>أعلى مبلغ</label>
            <input type="number" id="invoiceSearchAmountMax" min="0" step="1" />
          </div>
        </div>
        <div style="display:flex;gap:10px;">
          <button type="button" class="btn btn-primary" id="invoiceSearchBtn">بحث</button>
          <button type="button" class="btn btn-ghost" id="invoiceSearchResetBtn">عرض الكل</button>
        </div>
      </div>
    `);
    content.insertAdjacentHTML('beforeend', `<div id="invoicesTableWrap">${invoicesTableHtml}</div>`);

    document.getElementById('invoiceSearchBtn').addEventListener('click', async () => {
      const number = document.getElementById('invoiceSearchInput').value.trim();
      const customerName = document.getElementById('invoiceSearchCustomer').value.trim();
      const dateFrom = document.getElementById('invoiceSearchDateFrom').value;
      const dateTo = document.getElementById('invoiceSearchDateTo').value;
      const amountMin = document.getElementById('invoiceSearchAmountMin').value;
      const amountMax = document.getElementById('invoiceSearchAmountMax').value;
      const hasFilter = number || customerName || dateFrom || dateTo || amountMin || amountMax;
      const wrap = document.getElementById('invoicesTableWrap');
      wrap.innerHTML = '<div class="note-box">جارٍ البحث...</div>';
      const html = await renderTable({
        endpoint: '/sales/invoices',
        params: {
          ...branchParam(),
          number: number || undefined,
          customer_name: customerName || undefined,
          date_from: dateFrom || undefined,
          date_to: dateTo || undefined,
          amount_min: amountMin || undefined,
          amount_max: amountMax || undefined,
        },
        emptyText: hasFilter ? 'لا توجد فواتير تطابق معايير البحث' : 'لا توجد فواتير',
        columns: [
          { label: 'رقم الفاتورة', key: 'number' },
          { label: 'التاريخ', render: (r) => fmtDate(r.issue_date) },
          { label: 'العميل', render: (r) => esc((nameCache.customers || {})[r.customer_id] || '—') },
          { label: 'طريقة الدفع', render: (r) => (r.payment_method === 'CREDIT' ? 'آجل' : 'نقدي') },
          { label: 'الإجمالي', render: (r) => `<span class="num">${fmtMoney(r.total)}</span>` },
          { label: 'المدفوع', render: (r) => `<span class="num">${fmtMoney(r.paid_amount)}</span>` },
          { label: 'الحالة', render: (r) => badge(r.status) },
          { label: '', render: (r) => `<button class="btn btn-ghost" data-view-invoice="${esc(r.id)}" style="padding:4px 10px;font-size:13.5px;">عرض التفاصيل</button> <button class="btn btn-ghost" data-print-invoice="${esc(r.id)}" data-print-number="${esc(r.number)}" style="padding:4px 10px;font-size:13.5px;">طباعة PDF</button>` },
        ],
      });
      wrap.innerHTML = html;
    });

    document.getElementById('invoiceSearchResetBtn').addEventListener('click', () => {
      document.getElementById('invoiceSearchInput').value = '';
      document.getElementById('invoiceSearchCustomer').value = '';
      document.getElementById('invoiceSearchDateFrom').value = '';
      document.getElementById('invoiceSearchDateTo').value = '';
      document.getElementById('invoiceSearchAmountMin').value = '';
      document.getElementById('invoiceSearchAmountMax').value = '';
      document.getElementById('invoiceSearchBtn').click();
    });

    // ---------- منطق أصناف الفاتورة (جدول ديناميكي: إضافة/حذف صفوف) ----------
    let ivRowCounter = 0;

    function ivRowTemplate(rowId) {
      return `
        <div class="iv-item-row" data-row-id="${rowId}" style="display:grid;grid-template-columns:28px 2fr 0.8fr 0.9fr 0.7fr 0.7fr 1fr auto;gap:8px;align-items:center;margin-bottom:6px;">
          <span class="iv-item-num num" style="text-align:center;color:var(--text-muted);font-size:14.5px;"></span>
          <select class="iv-item-product">
            <option value="">— اختر الصنف —</option>
            ${productsList.map((p) => `<option value="${esc(p.id)}" data-price="${esc(p.sell_price)}">${esc(p.name)} (${esc(p.sku)})</option>`).join('')}
          </select>
          <input type="number" class="iv-item-qty" placeholder="الكمية" min="1" step="1" value="1" style="text-align:center;" />
          <input type="number" class="iv-item-price" placeholder="سعر الوحدة" min="0" step="1" style="text-align:center;" />
          <input type="number" class="iv-item-discount-pct" placeholder="0" min="0" max="100" step="1" value="0" style="text-align:center;" />
          <input type="number" class="iv-item-tax-pct" placeholder="0" min="0" max="100" step="1" value="0" style="text-align:center;" />
          <span class="iv-item-line-total num" style="text-align:center;font-weight:600;">0</span>
          <button type="button" class="btn btn-ghost iv-item-remove" style="padding:6px 10px;">✕</button>
        </div>
        <input type="text" class="iv-item-description" placeholder="وصف/ملاحظة إضافية لهذا الصنف (اختياري)" style="margin:0 0 10px 36px;font-size:14px;padding:6px 10px;width:calc(100% - 36px);" />
      `;
    }

    function addIvRow() {
      ivRowCounter += 1;
      document.getElementById('ivItemsContainer').insertAdjacentHTML('beforeend', ivRowTemplate(ivRowCounter));
    }

    function recalcIvTotal() {
      let subtotal = 0;
      let itemDiscountsTotal = 0;
      let taxTotal = 0;
      const rows = document.querySelectorAll('.iv-item-row');
      rows.forEach((row, idx) => {
        row.querySelector('.iv-item-num').textContent = idx + 1;
        const qty = Number(row.querySelector('.iv-item-qty').value) || 0;
        const price = Number(row.querySelector('.iv-item-price').value) || 0;
        const discountPct = Number(row.querySelector('.iv-item-discount-pct').value) || 0;
        const taxPct = Number(row.querySelector('.iv-item-tax-pct').value) || 0;
        const grossLine = qty * price;
        const lineDiscount = grossLine * (discountPct / 100);
        const lineAfterDiscount = grossLine - lineDiscount;
        const lineTax = lineAfterDiscount * (taxPct / 100);
        row.querySelector('.iv-item-line-total').textContent = fmtMoney(lineAfterDiscount + lineTax);
        subtotal += lineAfterDiscount;
        itemDiscountsTotal += lineDiscount;
        taxTotal += lineTax;
      });
      const extraDiscount = Number(document.getElementById('ivDiscount').value) || 0;
      const grandTotal = Math.max(subtotal + taxTotal - extraDiscount, 0);
      document.getElementById('ivItemsCount').textContent = `${rows.length} صنف`;
      document.getElementById('ivSummarySubtotal').textContent = fmtMoney(subtotal + itemDiscountsTotal);
      document.getElementById('ivSummaryDiscount').textContent = fmtMoney(itemDiscountsTotal + extraDiscount);
      document.getElementById('ivSummaryTax').textContent = fmtMoney(taxTotal);
      document.getElementById('ivGrandTotal').textContent = fmtMoney(grandTotal);
    }

    addIvRow(); // صف واحد افتراضي عند فتح الصفحة
    document.getElementById('ivDiscount').addEventListener('input', recalcIvTotal);

    // تفويض الأحداث (Event Delegation) على الحاوية نفسها - يشتغل تلقائيًا مع أي صف يُضاف لاحقًا
    // بدون حاجة لربط مستمع جديد لكل صف (المستمع مربوط بالحاوية الثابتة، لا يُدمَّر عند إضافة/حذف صفوف)
    document.getElementById('ivItemsContainer').addEventListener('change', (e) => {
      if (e.target.classList.contains('iv-item-product')) {
        const row = e.target.closest('.iv-item-row');
        const price = e.target.options[e.target.selectedIndex]?.dataset.price || '';
        row.querySelector('.iv-item-price').value = price;
        recalcIvTotal();
      }
    });
    document.getElementById('ivItemsContainer').addEventListener('input', (e) => {
      if (
        e.target.classList.contains('iv-item-qty') ||
        e.target.classList.contains('iv-item-price') ||
        e.target.classList.contains('iv-item-discount-pct') ||
        e.target.classList.contains('iv-item-tax-pct')
      ) {
        recalcIvTotal();
      }
    });
    document.getElementById('ivItemsContainer').addEventListener('click', (e) => {
      if (e.target.classList.contains('iv-item-remove')) {
        const rows = document.querySelectorAll('.iv-item-row');
        if (rows.length <= 1) return; // لازم يبقى صف واحد على الأقل
        const rowEl = e.target.closest('.iv-item-row');
        const descEl = rowEl.nextElementSibling; // سطر الوصف عنصر شقيق منفصل يلي الصف مباشرة
        if (descEl && descEl.classList.contains('iv-item-description')) descEl.remove();
        rowEl.remove();
        recalcIvTotal();
      }
    });

    document.getElementById('ivAddItemBtn').addEventListener('click', () => { addIvRow(); recalcIvTotal(); });

    // لما يتغيّر الفرع، نجيب مخازنه الفعلية (كل فرع مخزنه الخاص - لا يوجد مخزن عام مشترك)
    document.getElementById('ivBranch').addEventListener('change', async () => {
      const branchId = document.getElementById('ivBranch').value;
      const whSelect = document.getElementById('ivWarehouse');
      whSelect.innerHTML = '<option value="">جارٍ التحميل...</option>';
      whSelect.disabled = true;
      if (!branchId) {
        whSelect.innerHTML = '<option value="">— اختر الفرع أولاً —</option>';
        return;
      }
      try {
        const warehouses = await window.API.apiRequest(`/branches/${branchId}/warehouses`);
        if (!warehouses.length) {
          whSelect.innerHTML = '<option value="">لا توجد مخازن لهذا الفرع</option>';
          return;
        }
        whSelect.innerHTML = warehouses.map((w) => `<option value="${esc(w.id)}">${esc(w.name)}</option>`).join('');
        whSelect.disabled = false;
      } catch (err) {
        whSelect.innerHTML = `<option value="">تعذّر جلب المخازن</option>`;
      }
    });

    document.getElementById('newInvoiceSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('newInvoiceMsg');
      const btn = document.getElementById('newInvoiceSaveBtn');
      msg.textContent = '';
      msg.style.color = '';

      const branchId = document.getElementById('ivBranch').value;
      const warehouseId = document.getElementById('ivWarehouse').value;

      if (!branchId || !warehouseId) {
        msg.textContent = 'يجب اختيار الفرع والمخزن';
        msg.style.color = 'var(--danger)';
        return;
      }

      // نبني قائمة الأصناف من كل صفوف الجدول، مع تحقق دقيق لكل صف
      const items = [];
      const rows = document.querySelectorAll('.iv-item-row');
      for (const row of rows) {
        const productId = row.querySelector('.iv-item-product').value;
        const qty = row.querySelector('.iv-item-qty').value;
        const price = row.querySelector('.iv-item-price').value;
        const discountPct = row.querySelector('.iv-item-discount-pct').value;
        const taxPct = row.querySelector('.iv-item-tax-pct').value;
        const description = row.nextElementSibling?.classList.contains('iv-item-description')
          ? row.nextElementSibling.value.trim()
          : '';

        if (!productId && !qty && !price) continue; // صف فاضي تمامًا - نتجاهله بصمت (مثلاً صف زائد ما استُخدم)
        if (!productId) {
          msg.textContent = 'يجب اختيار صنف لكل صف مُعبَّى';
          msg.style.color = 'var(--danger)';
          return;
        }
        if (!qty || Number(qty) <= 0 || !Number.isInteger(Number(qty))) {
          msg.textContent = 'الكمية يجب أن تكون رقمًا صحيحًا أكبر من صفر لكل صنف';
          msg.style.color = 'var(--danger)';
          return;
        }
        if (price === '' || Number(price) < 0 || !Number.isInteger(Number(price))) {
          msg.textContent = 'سعر الوحدة يجب أن يكون رقمًا صحيحًا لكل صنف';
          msg.style.color = 'var(--danger)';
          return;
        }
        if (discountPct !== '' && (Number(discountPct) < 0 || Number(discountPct) > 100)) {
          msg.textContent = 'نسبة الخصم يجب أن تكون بين 0 و100 لكل صنف';
          msg.style.color = 'var(--danger)';
          return;
        }
        if (taxPct !== '' && (Number(taxPct) < 0 || Number(taxPct) > 100)) {
          msg.textContent = 'نسبة الضريبة يجب أن تكون بين 0 و100 لكل صنف';
          msg.style.color = 'var(--danger)';
          return;
        }
        items.push({
          product_id: productId,
          quantity: Number(qty),
          unit_price: Number(price),
          discount_percent: Number(discountPct) || 0,
          tax_rate: Number(taxPct) || 0,
          description: description || null,
        });
      }

      if (!items.length) {
        msg.textContent = 'أضف صنفًا واحدًا على الأقل';
        msg.style.color = 'var(--danger)';
        return;
      }

      const discountValue = document.getElementById('ivDiscount').value;
      if (discountValue !== '' && (!Number.isInteger(Number(discountValue)) || Number(discountValue) < 0)) {
        msg.textContent = 'الخصم يجب أن يكون رقمًا صحيحًا (صفر أو أكبر)';
        msg.style.color = 'var(--danger)';
        return;
      }

      const currency = document.getElementById('ivCurrency').value;
      const exchangeRate = Number(document.getElementById('ivExchangeRate').value) || 1;
      if (currency === 'USD' && exchangeRate <= 0) {
        msg.textContent = 'سعر الصرف يجب أن يكون أكبر من صفر';
        msg.style.color = 'var(--danger)';
        return;
      }

      // كل التحقق نجح - نبني معاينة كاملة للفاتورة ونعرضها، والحفظ الفعلي يصير بس بعد
      // ما يضغط المستخدم "تأكيد الحفظ" داخل شاشة المعاينة (مو فورًا عند الضغط على الزر هنا)
      const paymentMethodVal = document.getElementById('ivPaymentMethod').value;
      const selectedCustomerId = document.getElementById('ivCustomerId').value;
      const newCustomerName = document.getElementById('ivNewCustomerName').value.trim();

      let customerPreview = { name: 'بدون عميل محدد', phone: '', address: '' };
      if (selectedCustomerId) {
        const c = customersList.find((x) => x.id === selectedCustomerId);
        if (c) customerPreview = { name: c.name, phone: c.phone || '—', address: c.address || '—' };
      } else if (newCustomerName) {
        customerPreview = {
          name: `${newCustomerName} (عميل جديد)`,
          phone: document.getElementById('ivNewCustomerPhone').value.trim() || '—',
          address: document.getElementById('ivNewCustomerAddress').value.trim() || '—',
        };
      }

      const branchName = branchesList.find((b) => b.id === branchId)?.name || '—';
      const subtotalPreview = document.getElementById('ivSummarySubtotal').textContent;
      const discountPreview = document.getElementById('ivSummaryDiscount').textContent;
      const taxPreview = document.getElementById('ivSummaryTax').textContent;
      const grandTotalPreview = document.getElementById('ivGrandTotal').textContent;

      const itemsPreviewRows = items.map((it) => {
        const p = productsList.find((x) => x.id === it.product_id);
        return `
          <tr>
            <td>${esc(p ? p.name : it.product_id)}</td>
            <td class="num">${fmtQty(it.quantity)}</td>
            <td class="num">${fmtMoney(it.unit_price)}</td>
          </tr>
        `;
      }).join('');

      showDetailModal('معاينة الفاتورة قبل التأكيد النهائي', `
        <div style="font-size:15px;line-height:2;margin-bottom:14px;">
          <strong>الفرع:</strong> ${esc(branchName)}<br>
          <strong>العميل:</strong> ${esc(customerPreview.name)}<br>
          <strong>العنوان:</strong> ${esc(customerPreview.address)} &nbsp; | &nbsp; <strong>الهاتف:</strong> ${esc(customerPreview.phone)}<br>
          <strong>طريقة التسديد:</strong> ${paymentMethodVal === 'CREDIT' ? 'آجل' : 'نقدي'}<br>
          <strong>العملة:</strong> ${currency === 'USD' ? `دولار أمريكي (سعر الصرف: ${fmtMoney(exchangeRate)} د.ع)` : 'دينار عراقي'}
        </div>
        <div class="table-wrap"><table class="data-table">
          <thead><tr><th>الصنف</th><th>الكمية</th><th>سعر الوحدة</th></tr></thead>
          <tbody>${itemsPreviewRows}</tbody>
        </table></div>
        <div style="margin-top:14px;font-size:15px;color:var(--text-muted);line-height:1.9;">
          إجمالي الأصناف: <span class="num">${subtotalPreview}</span><br>
          إجمالي الخصم: <span class="num">${discountPreview}</span><br>
          الضريبة: <span class="num">${taxPreview}</span><br>
          <strong style="color:var(--text);">المبلغ الإجمالي: <span class="num">${grandTotalPreview}</span></strong>
        </div>
        <div style="display:flex;gap:10px;margin-top:18px;">
          <button type="button" class="btn btn-primary" id="ivConfirmSaveBtn">تأكيد الحفظ</button>
          <button type="button" class="btn btn-ghost" id="ivBackToEditBtn">رجوع للتعديل</button>
        </div>
        <div id="ivConfirmMsg" style="font-size:14.5px;margin-top:10px;"></div>
      `, 'invoice');

      document.getElementById('ivBackToEditBtn').addEventListener('click', () => {
        document.getElementById('detailModalOverlay').remove();
      });

      document.getElementById('ivConfirmSaveBtn').addEventListener('click', async () => {
        const confirmBtn = document.getElementById('ivConfirmSaveBtn');
        const confirmMsg = document.getElementById('ivConfirmMsg');
        confirmBtn.disabled = true;
        confirmMsg.textContent = '';
        try {
          // إذا اختار عميلاً موجودًا من البحث الكتابي، نستخدم معرّفه مباشرة. غير هيك، لو عبّى
          // لوحة "خيارات متقدمة" لعميل جديد، ننشئه الآن فعليًا (بعد التأكيد، مو قبله) بكل بياناته
          let customerId = selectedCustomerId || null;
          if (!customerId && newCustomerName) {
            const newCustomer = await window.API.apiRequest('/customers', {
              method: 'POST',
              body: {
                name: newCustomerName,
                phone: document.getElementById('ivNewCustomerPhone').value.trim() || null,
                address: document.getElementById('ivNewCustomerAddress').value.trim() || null,
                governorate: document.getElementById('ivNewCustomerGovernorate').value.trim() || null,
                credit_limit: Number(document.getElementById('ivNewCustomerCreditLimit').value) || 0,
                notes: document.getElementById('ivNewCustomerNotes').value.trim() || null,
              },
            });
            customerId = newCustomer.id;
          }

          const issueDateValue = document.getElementById('ivIssueDate').value;
          const dueDateValue = document.getElementById('ivDueDate').value;

          await window.API.apiRequest('/sales/invoices', {
            method: 'POST',
            body: {
              branch_id: branchId,
              warehouse_id: warehouseId,
              customer_id: customerId,
              payment_method: paymentMethodVal,
              discount: Number(discountValue) || 0,
              issue_date: issueDateValue ? new Date(issueDateValue).toISOString() : null,
              due_date: dueDateValue ? new Date(dueDateValue).toISOString() : null,
              notes: document.getElementById('ivNotes').value.trim() || null,
              currency,
              exchange_rate: exchangeRate,
              items,
            },
          });
          confirmMsg.textContent = 'تم إنشاء الفاتورة بنجاح';
          confirmMsg.style.color = 'var(--success)';
          setTimeout(() => {
            document.getElementById('detailModalOverlay')?.remove();
            pages.sales();
          }, 900);
        } catch (err) {
          confirmMsg.textContent = err.message || 'تعذّر إنشاء الفاتورة';
          confirmMsg.style.color = 'var(--danger)';
          confirmBtn.disabled = false;
        }
      });
    });
  },


  async quotes() {
    content.innerHTML = pageHeader('عروض الأسعار', 'لا تمس المخزون أو المحاسبة إلا بعد تحويلها فعليًا لفاتورة بيع');
    content.innerHTML += await renderTable({
      endpoint: '/quotes',
      params: branchParam(),
      emptyText: 'لا توجد عروض أسعار',
      columns: [
        { label: 'الرقم', key: 'number' },
        { label: 'التاريخ', render: (r) => fmtDate(r.created_at) },
        { label: 'صالح حتى', render: (r) => fmtDate(r.valid_until) },
        { label: 'الإجمالي', render: (r) => `<span class="num">${fmtMoney(r.total)}</span>` },
        { label: 'الحالة', render: (r) => badge(r.status) },
      ],
    });
  },

  async returns() {
    let invoicesList = [];
    let productsList = [];
    try {
      invoicesList = await window.API.apiRequest('/sales/invoices', { params: branchParam() });
    } catch (_) {
      invoicesList = [];
    }
    try {
      productsList = await window.API.apiRequest('/products');
    } catch (_) {
      productsList = [];
    }
    const productNameById = Object.fromEntries(productsList.map((p) => [p.id, p.name]));

    const salesReturnsTableHtml = await renderTable({
      endpoint: '/sales/returns',
      params: branchParam(),
      emptyText: 'لا توجد مرتجعات مبيعات',
      columns: [
        { label: 'الرقم', key: 'number' },
        { label: 'التاريخ', render: (r) => fmtDate(r.created_at) },
        { label: 'الإجمالي', render: (r) => `<span class="num">${fmtMoney(r.total)}</span>` },
        { label: 'الحالة', render: (r) => badge(r.status) },
        { label: '', render: (r) => `<button class="btn btn-ghost" data-view-return="${esc(r.id)}" data-return-kind="sales" style="padding:4px 10px;font-size:13.5px;">عرض التفاصيل</button>` },
      ],
    });

    content.innerHTML = pageHeader('مرتجعات المبيعات', 'مرتجعات العملاء — كل مرتجع مرتبط إجباريًا بفاتورة بيع أصلية', { page: 'salesHub', label: 'المبيعات' });

    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;max-width:640px;margin-bottom:20px;">
        <h3 style="margin:0 0 16px;font-size:17px;">مرتجع بيع جديد (الفاتورة كاملة أو بعض أصنافها)</h3>
        <div style="display:flex;flex-direction:column;gap:14px;">
          <div class="field">
            <label>الفاتورة الأصلية</label>
            <select id="srInvoice">
              <option value="">— اختر الفاتورة —</option>
              ${invoicesList.map((inv) => `<option value="${esc(inv.id)}">${esc(inv.number)} — ${fmtMoney(inv.total)} د.ع</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>المخزن (الذي تُعاد له البضاعة)</label>
            <select id="srWarehouse" disabled>
              <option value="">— اختر الفاتورة أولاً —</option>
            </select>
          </div>
          <div id="srItemsArea" style="font-size:14.5px;color:var(--text-muted);">اختر فاتورة لعرض أصنافها</div>
          <div id="srMsg" style="font-size:14.5px;"></div>
          <button type="button" class="btn btn-primary" id="srSaveBtn">إنشاء المرتجع</button>
        </div>
      </div>
    `);

    content.insertAdjacentHTML('beforeend', salesReturnsTableHtml);

    // بناء جدول أصناف الفاتورة داخل #srItemsArea - كل صف: اسم الصنف، الكمية الأصلية،
    // حقل "كمية الإرجاع" (يبدأ بصفر)، وحقل سعر الوحدة (معبّى من سعر الفاتورة الأصلي، قابل للتعديل)
    function renderReturnItemsTable(items) {
      const rows = items.map((it, idx) => `
        <tr>
          <td>${esc(productNameById[it.product_id] || it.product_id)}</td>
          <td class="num" style="text-align:center;">${fmtQty(it.quantity)}</td>
          <td style="text-align:center;"><input type="number" class="sr-item-qty" data-idx="${idx}" min="0" max="${it.quantity}" step="1" value="0" style="width:80px;text-align:center;" /></td>
          <td style="text-align:center;"><input type="number" class="sr-item-price" data-idx="${idx}" min="0" step="1" value="${esc(it.unit_price)}" style="width:100px;text-align:center;" /></td>
          <td>${returnReasonCellHtml(idx, 'sr')}</td>
        </tr>
      `).join('');
      return `
        <div class="field">
          <label style="display:flex;justify-content:space-between;align-items:center;">
            <span>أصناف الفاتورة - حدّد كمية الإرجاع لكل صنف (اتركها صفر لعدم إرجاعه)</span>
            <button type="button" class="btn btn-ghost" id="srSelectAllBtn" style="padding:4px 10px;font-size:13.5px;">إرجاع الفاتورة بالكامل</button>
          </label>
          <div class="table-wrap">
            <table class="data-table" style="table-layout:fixed;width:100%;">
              <colgroup><col><col style="width:100px;"><col style="width:100px;"><col style="width:100px;"><col style="width:180px;"></colgroup>
              <thead><tr><th>الصنف</th><th style="text-align:center;">الكمية الأصلية</th><th style="text-align:center;">كمية الإرجاع</th><th style="text-align:center;">سعر الوحدة</th><th>سبب الإرجاع</th></tr></thead>
              <tbody>${rows}</tbody>
            </table>
          </div>
        </div>
      `;
    }

    let currentInvoiceItems = []; // نحتفظ بأصناف الفاتورة المختارة حاليًا لاستخدامها وقت الحفظ

    // لما يختار المستخدم فاتورة، نجيب تفاصيلها الكاملة (أصنافها + فرعها) لنعبّي الجدول والمخزن
    document.getElementById('srInvoice').addEventListener('change', async () => {
      const invoiceId = document.getElementById('srInvoice').value;
      const warehouseSelect = document.getElementById('srWarehouse');
      const itemsArea = document.getElementById('srItemsArea');

      if (!invoiceId) {
        itemsArea.innerHTML = 'اختر فاتورة لعرض أصنافها';
        warehouseSelect.innerHTML = '<option value="">— اختر الفاتورة أولاً —</option>';
        warehouseSelect.disabled = true;
        currentInvoiceItems = [];
        return;
      }

      itemsArea.innerHTML = 'جارٍ التحميل...';
      warehouseSelect.innerHTML = '<option value="">جارٍ التحميل...</option>';
      try {
        const invoice = await window.API.apiRequest(`/sales/invoices/${invoiceId}`);
        currentInvoiceItems = invoice.items;
        itemsArea.innerHTML = renderReturnItemsTable(currentInvoiceItems);

        document.getElementById('srSelectAllBtn').addEventListener('click', () => {
          document.querySelectorAll('.sr-item-qty').forEach((input) => {
            const idx = Number(input.dataset.idx);
            input.value = currentInvoiceItems[idx].quantity;
          });
        });
        // إظهار حقل الكتابة الحرة لما يُختار "أخرى" بسبب صنف معيّن
        itemsArea.addEventListener('change', (e) => {
          if (e.target.classList.contains('sr-item-reason')) {
            const idx = e.target.dataset.idx;
            const customInput = itemsArea.querySelector(`.sr-item-reason-custom[data-idx="${idx}"]`);
            customInput.style.display = e.target.value === 'أخرى' ? 'block' : 'none';
          }
        });

        const warehouses = await window.API.apiRequest(`/branches/${invoice.branch_id}/warehouses`);
        warehouseSelect.innerHTML = warehouses.map((w) => `<option value="${esc(w.id)}">${esc(w.name)}</option>`).join('');
        warehouseSelect.disabled = false;
      } catch (err) {
        itemsArea.innerHTML = 'تعذّر جلب تفاصيل الفاتورة';
        warehouseSelect.innerHTML = '<option value="">تعذّر جلب المخازن</option>';
        currentInvoiceItems = [];
      }
    });

    document.getElementById('srSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('srMsg');
      const btn = document.getElementById('srSaveBtn');
      msg.textContent = '';
      msg.style.color = '';

      const invoiceId = document.getElementById('srInvoice').value;
      const warehouseId = document.getElementById('srWarehouse').value;

      if (!invoiceId || !warehouseId) {
        msg.textContent = 'يجب اختيار الفاتورة والمخزن';
        msg.style.color = 'var(--danger)';
        return;
      }

      // نجمع فقط الأصناف اللي كمية إرجاعها أكبر من صفر
      const qtyInputs = document.querySelectorAll('.sr-item-qty');
      const priceInputs = document.querySelectorAll('.sr-item-price');
      const items = [];
      for (let i = 0; i < qtyInputs.length; i++) {
        const qty = qtyInputs[i].value;
        const idx = Number(qtyInputs[i].dataset.idx);
        if (!qty || Number(qty) <= 0) continue;
        if (!Number.isInteger(Number(qty))) {
          msg.textContent = 'كمية الإرجاع يجب أن تكون رقمًا صحيحًا';
          msg.style.color = 'var(--danger)';
          return;
        }
        if (Number(qty) > currentInvoiceItems[idx].quantity) {
          msg.textContent = 'كمية الإرجاع لا يمكن أن تتجاوز الكمية الأصلية بالفاتورة';
          msg.style.color = 'var(--danger)';
          return;
        }
        const price = priceInputs[i].value;
        if (price === '' || !Number.isInteger(Number(price)) || Number(price) < 0) {
          msg.textContent = 'سعر الوحدة يجب أن يكون رقمًا صحيحًا';
          msg.style.color = 'var(--danger)';
          return;
        }
        // سبب الإرجاع لهذا الصنف تحديدًا - من القائمة المنسدلة، أو النص الحر لو اختار "أخرى"
        const reasonSelect = document.querySelector(`.sr-item-reason[data-idx="${idx}"]`);
        const reasonCustom = document.querySelector(`.sr-item-reason-custom[data-idx="${idx}"]`);
        let itemReason = reasonSelect.value || null;
        if (itemReason === 'أخرى') {
          itemReason = reasonCustom.value.trim() || 'أخرى';
        }
        items.push({
          product_id: currentInvoiceItems[idx].product_id,
          quantity: Number(qty),
          unit_price: Number(price),
          reason: itemReason,
        });
      }

      if (!items.length) {
        msg.textContent = 'حدّد كمية إرجاع أكبر من صفر لصنف واحد على الأقل';
        msg.style.color = 'var(--danger)';
        return;
      }

      btn.disabled = true;
      try {
        await window.API.apiRequest('/sales/returns', {
          method: 'POST',
          body: {
            invoice_id: invoiceId,
            warehouse_id: warehouseId,
            items,
          },
        });
        msg.textContent = 'تم إنشاء المرتجع بنجاح';
        msg.style.color = 'var(--success)';
        setTimeout(() => pages.returns(), 900);
      } catch (err) {
        msg.textContent = err.message || 'تعذّر إنشاء المرتجع';
        msg.style.color = 'var(--danger)';
        btn.disabled = false;
      }
    });
  },

  async purchaseReturns() {
    let receivedOrders = [];
    let productsList = [];
    let allReturns = [];
    try {
      const allOrders = await window.API.apiRequest('/purchases/orders', { params: branchParam() });
      receivedOrders = allOrders.filter((o) => o.status === 'RECEIVED'); // مرتجع شراء منطقي فقط لأمر تم استلامه فعليًا
    } catch (_) {
      receivedOrders = [];
    }
    try {
      productsList = await window.API.apiRequest('/products');
    } catch (_) {
      productsList = [];
    }
    try {
      allReturns = await window.API.apiRequest('/purchases/returns', { params: branchParam() });
    } catch (_) {
      allReturns = [];
    }
    const productNameById = Object.fromEntries(productsList.map((p) => [p.id, p.name]));
    const supplierMap = await getSuppliersMap();
    // نحتاج supplier_id لكل مرتجع للفلترة/البحث بالاسم - يجيء عبر أمر الشراء المرتبط (الباك إند
    // ما يرجّع supplier_id مباشرة بجسم المرتجع)، فنبنيه من خرائط الأوامر أعلاه لو محتاجينه لاحقًا

    content.innerHTML = pageHeader('مرتجعات المشتريات', 'إرجاع بضاعة لمورّد — ينقص المخزون فعليًا وينقص رصيد ذمم المورّد الدائنة', { page: 'purchasesHub', label: 'المشتريات' });

    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:24px;margin-bottom:20px;">
        <h3 style="margin:0 0 18px;font-size:17px;">مرتجع شراء جديد (الأمر كامل أو بعض أصنافه)</h3>
        <div class="field" style="max-width:420px;margin-bottom:16px;">
          <label>أمر الشراء الأصلي (المستلمة فقط)</label>
          <select id="prOrder">
            <option value="">— اختر أمر الشراء —</option>
            ${receivedOrders.map((po) => `<option value="${esc(po.id)}">${esc(po.number)} — ${fmtMoney(po.total)} د.ع</option>`).join('')}
          </select>
        </div>
        <div id="prOrderInfo" style="display:none;background:var(--surface-2);border-radius:var(--radius);padding:12px 16px;margin-bottom:16px;font-size:14.5px;color:var(--text-muted);line-height:1.9;"></div>
        <div id="prItemsArea" style="font-size:14.5px;color:var(--text-muted);margin-bottom:16px;">اختر أمر شراء لعرض أصنافه</div>
        <div id="prMsg" style="font-size:14.5px;margin-bottom:10px;"></div>
        <button type="button" class="btn btn-primary" id="prSaveBtn">إنشاء المرتجع</button>
      </div>
    `);

    content.insertAdjacentHTML('beforeend', `
      <div style="display:grid;grid-template-columns:2fr 1fr 1fr;gap:12px;margin-bottom:14px;">
        <input type="text" id="prSearchText" placeholder="ابحث برقم المرتجع أو اسم المورّد..." />
        <input type="date" id="prSearchFrom" title="من تاريخ" />
        <input type="date" id="prSearchTo" title="إلى تاريخ" />
      </div>
      <div id="prTableWrap"></div>
    `);

    // نبني خريطة (رقم أمر الشراء → اسم المورّد) من نفس الأوامر المستلمة أعلاه، لعرض اسم المورّد
    // بجدول المرتجعات بدون أي طلب إضافي للباك إند (المرتجع نفسه لا يرجّع supplier_id مباشرة)
    const orderSupplierByOrderId = {};
    receivedOrders.forEach((po) => { orderSupplierByOrderId[po.id] = supplierMap[po.supplier_id] || ''; });

    function renderPrTable(returnsToShow) {
      const wrap = document.getElementById('prTableWrap');
      if (!returnsToShow.length) {
        wrap.innerHTML = `<div class="table-wrap"><table class="data-table"><tbody><tr><td class="loading-row">لا توجد نتائج مطابقة</td></tr></tbody></table></div>`;
        return;
      }
      const rows = returnsToShow.map((r) => `
        <tr>
          <td>${esc(r.number)}</td>
          <td>${esc(orderSupplierByOrderId[r.purchase_order_id] || '—')}</td>
          <td>${fmtDate(r.created_at)}</td>
          <td class="num" style="white-space:nowrap;">${fmtMoney(r.total)}</td>
          <td>${badge(r.status)}</td>
          <td><button class="btn btn-primary" data-view-return="${esc(r.id)}" data-return-kind="purchases" style="padding:5px 14px;font-size:13.5px;">عرض التفاصيل</button></td>
        </tr>
      `).join('');
      wrap.innerHTML = `
        <div class="table-wrap"><table class="data-table">
          <thead><tr><th>الرقم</th><th>المورّد</th><th>التاريخ</th><th>الإجمالي</th><th>الحالة</th><th></th></tr></thead>
          <tbody>${rows}</tbody>
        </table></div>
      `;
    }

    function applyPrFilters() {
      const q = document.getElementById('prSearchText').value.trim().toLowerCase();
      const from = document.getElementById('prSearchFrom').value;
      const to = document.getElementById('prSearchTo').value;
      const filtered = allReturns.filter((r) => {
        if (q) {
          const supplierName = (orderSupplierByOrderId[r.purchase_order_id] || '').toLowerCase();
          const matchesText = r.number.toLowerCase().includes(q) || supplierName.includes(q);
          if (!matchesText) return false;
        }
        const rDate = (r.created_at || '').slice(0, 10);
        if (from && rDate < from) return false;
        if (to && rDate > to) return false;
        return true;
      });
      renderPrTable(filtered);
    }

    renderPrTable(allReturns);
    document.getElementById('prSearchText').addEventListener('input', applyPrFilters);
    document.getElementById('prSearchFrom').addEventListener('change', applyPrFilters);
    document.getElementById('prSearchTo').addEventListener('change', applyPrFilters);

    function renderPrItemsTable(items) {
      const rows = items.map((it, idx) => `
        <tr>
          <td>${esc(productNameById[it.product_id] || it.product_id)}</td>
          <td class="num" style="text-align:center;">${fmtQty(it.quantity)}</td>
          <td style="text-align:center;"><input type="number" class="pr-item-qty" data-idx="${idx}" min="0" max="${it.quantity}" step="1" value="0" style="width:80px;text-align:center;" /></td>
          <td style="text-align:center;"><input type="number" class="pr-item-cost" data-idx="${idx}" min="0" step="1" value="${esc(it.unit_cost)}" style="width:100px;text-align:center;" /></td>
          <td>${returnReasonCellHtml(idx, 'pr')}</td>
        </tr>
      `).join('');
      return `
        <div class="field">
          <label style="display:flex;justify-content:space-between;align-items:center;">
            <span>أصناف الأمر - حدّد كمية الإرجاع لكل صنف (اتركها صفر لعدم إرجاعه)</span>
            <button type="button" class="btn btn-ghost" id="prSelectAllBtn" style="padding:4px 10px;font-size:13.5px;">إرجاع الأمر بالكامل</button>
          </label>
          <div class="table-wrap">
            <table class="data-table" style="table-layout:fixed;width:100%;">
              <colgroup><col><col style="width:100px;"><col style="width:100px;"><col style="width:100px;"><col style="width:180px;"></colgroup>
              <thead><tr><th>الصنف</th><th style="text-align:center;">الكمية الأصلية</th><th style="text-align:center;">كمية الإرجاع</th><th style="text-align:center;">سعر التكلفة</th><th>سبب الإرجاع</th></tr></thead>
              <tbody>${rows}</tbody>
            </table>
          </div>
        </div>
      `;
    }

    let currentOrder = null;

    document.getElementById('prOrder').addEventListener('change', async () => {
      const orderId = document.getElementById('prOrder').value;
      const itemsArea = document.getElementById('prItemsArea');
      const orderInfo = document.getElementById('prOrderInfo');

      if (!orderId) {
        itemsArea.innerHTML = 'اختر أمر شراء لعرض أصنافه';
        orderInfo.style.display = 'none';
        currentOrder = null;
        return;
      }

      itemsArea.innerHTML = 'جارٍ التحميل...';
      try {
        currentOrder = await window.API.apiRequest(`/purchases/orders/${orderId}`);
        itemsArea.innerHTML = renderPrItemsTable(currentOrder.items);

        // لوحة تأكيد سريعة (مورّد/تاريخ الأمر الأصلي/عدد الأصناف) - تخلّي المستخدم متأكد من صحة
        // الأمر المختار قبل ما يرجّع أي بضاعة، بدل ما يعتمد بس على رقم الأمر بالقائمة المنسدلة
        orderInfo.style.display = 'block';
        orderInfo.innerHTML = `
          المورّد: <strong>${esc(supplierMap[currentOrder.supplier_id] || '—')}</strong> &nbsp;|&nbsp;
          تاريخ الأمر الأصلي: <strong>${fmtDate(currentOrder.order_date)}</strong> &nbsp;|&nbsp;
          عدد الأصناف بالأمر: <strong>${currentOrder.items.length}</strong>
        `;

        document.getElementById('prSelectAllBtn').addEventListener('click', () => {
          document.querySelectorAll('.pr-item-qty').forEach((input) => {
            const idx = Number(input.dataset.idx);
            input.value = currentOrder.items[idx].quantity;
          });
        });
        // إظهار حقل الكتابة الحرة لما يُختار "أخرى" بسبب صنف معيّن
        itemsArea.addEventListener('change', (e) => {
          if (e.target.classList.contains('pr-item-reason')) {
            const idx = e.target.dataset.idx;
            const customInput = itemsArea.querySelector(`.pr-item-reason-custom[data-idx="${idx}"]`);
            customInput.style.display = e.target.value === 'أخرى' ? 'block' : 'none';
          }
        });
      } catch (err) {
        itemsArea.innerHTML = 'تعذّر جلب تفاصيل أمر الشراء';
        orderInfo.style.display = 'none';
        currentOrder = null;
      }
    });

    document.getElementById('prSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('prMsg');
      const btn = document.getElementById('prSaveBtn');
      msg.textContent = '';
      msg.style.color = '';

      const orderId = document.getElementById('prOrder').value;
      if (!orderId || !currentOrder) {
        msg.textContent = 'يجب اختيار أمر الشراء';
        msg.style.color = 'var(--danger)';
        return;
      }

      const qtyInputs = document.querySelectorAll('.pr-item-qty');
      const costInputs = document.querySelectorAll('.pr-item-cost');
      const items = [];
      for (let i = 0; i < qtyInputs.length; i++) {
        const qty = qtyInputs[i].value;
        const idx = Number(qtyInputs[i].dataset.idx);
        if (!qty || Number(qty) <= 0) continue;
        if (!Number.isInteger(Number(qty))) {
          msg.textContent = 'كمية الإرجاع يجب أن تكون رقمًا صحيحًا';
          msg.style.color = 'var(--danger)';
          return;
        }
        if (Number(qty) > currentOrder.items[idx].quantity) {
          msg.textContent = 'كمية الإرجاع لا يمكن أن تتجاوز الكمية الأصلية بالأمر';
          msg.style.color = 'var(--danger)';
          return;
        }
        const cost = costInputs[i].value;
        if (cost === '' || !Number.isInteger(Number(cost)) || Number(cost) < 0) {
          msg.textContent = 'سعر التكلفة يجب أن يكون رقمًا صحيحًا';
          msg.style.color = 'var(--danger)';
          return;
        }
        // سبب الإرجاع لهذا الصنف تحديدًا - من القائمة المنسدلة، أو النص الحر لو اختار "أخرى"
        const reasonSelect = document.querySelector(`.pr-item-reason[data-idx="${idx}"]`);
        const reasonCustom = document.querySelector(`.pr-item-reason-custom[data-idx="${idx}"]`);
        let itemReason = reasonSelect.value || null;
        if (itemReason === 'أخرى') {
          itemReason = reasonCustom.value.trim() || 'أخرى';
        }
        items.push({
          product_id: currentOrder.items[idx].product_id,
          quantity: Number(qty),
          unit_cost: Number(cost),
          reason: itemReason,
        });
      }

      if (!items.length) {
        msg.textContent = 'حدّد كمية إرجاع أكبر من صفر لصنف واحد على الأقل';
        msg.style.color = 'var(--danger)';
        return;
      }

      btn.disabled = true;
      try {
        await window.API.apiRequest('/purchases/returns', {
          method: 'POST',
          body: {
            purchase_order_id: orderId,
            warehouse_id: currentOrder.warehouse_id,
            supplier_id: currentOrder.supplier_id,
            items,
          },
        });
        msg.textContent = 'تم إنشاء المرتجع بنجاح';
        msg.style.color = 'var(--success)';
        setTimeout(() => pages.purchaseReturns(), 900);
      } catch (err) {
        msg.textContent = err.message || 'تعذّر إنشاء المرتجع';
        msg.style.color = 'var(--danger)';
        btn.disabled = false;
      }
    });
  },

  async purchasesHub() {
    const tiles = [
      { page: 'purchases', label: 'فواتير الشراء', color: '#2563EB', icon: 'bag' },
      { page: 'purchaseReturns', label: 'مرتجعات المشتريات', color: '#0F9B8E', icon: 'undo' },
      { page: 'supplierDebts', label: 'إشعارات مدينة', color: '#DC2626', icon: 'alert' },
      { page: 'suppliers', label: 'إدارة الموردين', color: '#16A34A', icon: 'users' },
      { page: 'supplierPayments', label: 'مدفوعات الموردين', color: '#0F9B8E', icon: 'wallet' },
      { page: 'purchaseSettings', label: 'إعدادات المشتريات', color: '#475569', icon: 'gear' },
    ];
    const tilesHtml = tiles.map((t) => `
      <button type="button" class="home-tile" data-page="${t.page}">
        <span class="home-tile-icon" style="${tileIconStyle(t.color, t.icon)}"></span>
        <span class="home-tile-label">${esc(t.label)}</span>
      </button>
    `).join('');

    content.innerHTML = `
      <div class="home-launcher">
        <div class="home-tiles-grid">${tilesHtml}</div>
      </div>
    `;
    document.querySelectorAll('.home-tile').forEach((tile) => {
      tile.addEventListener('click', () => window.Router.navigateTo(tile.dataset.page));
    });
  },

  async financeHub() {
    const tiles = [
      { page: 'cashbox', label: 'الصندوق', color: '#0F9B8E', icon: 'wallet' },
      { page: 'expenses', label: 'المصروفات', color: '#DC2626', icon: 'receipt' },
      { page: 'receiptVouchers', label: 'سندات القبض', color: '#16A34A', icon: 'check' },
      { page: 'paymentVouchers', label: 'سندات الصرف', color: '#EA580C', icon: 'receipt' },
      { page: 'bankAccounts', label: 'الخزائن والحسابات البنكية', color: '#2563EB', icon: 'box' },
      { page: 'journal', label: 'القيود اليومية', color: '#7C3AED', icon: 'notebook' },
      { page: 'accounts', label: 'دليل الحسابات', color: '#0891B2', icon: 'book' },
      { page: 'accountingPeriods', label: 'الفترات المحاسبية', color: '#9333EA', icon: 'clock' },
      { page: 'debtorCreditorAccounts', label: 'الحسابات المدينة والدائنة', color: '#CA8A04', icon: 'users' },
      { page: 'financeSettings', label: 'إعدادات المالية', color: '#475569', icon: 'gear' },
    ];
    const tilesHtml = tiles.map((t) => `
      <button type="button" class="home-tile" data-page="${t.page}">
        <span class="home-tile-icon" style="${tileIconStyle(t.color, t.icon)}"></span>
        <span class="home-tile-label">${esc(t.label)}</span>
      </button>
    `).join('');

    content.innerHTML = `
      <div class="home-launcher">
        <div class="home-tiles-grid">${tilesHtml}</div>
      </div>
    `;
    document.querySelectorAll('.home-tile').forEach((tile) => {
      tile.addEventListener('click', () => window.Router.navigateTo(tile.dataset.page));
    });
  },

  async salesHub() {
    const tiles = [
      { page: 'sales', label: 'فواتير المبيعات', color: '#2563EB', icon: 'cart' },
      { page: 'returns', label: 'مرتجعات المبيعات', color: '#0F9B8E', icon: 'undo' },
      { page: 'customerDebts', label: 'إشعارات دائنة', color: '#DC2626', icon: 'alert' },
      { page: 'customers', label: 'إدارة العملاء', color: '#16A34A', icon: 'users' },
      { page: 'customerPayments', label: 'مدفوعات العملاء', color: '#0F9B8E', icon: 'wallet' },
      { page: 'salesSettings', label: 'إعدادات المبيعات', color: '#475569', icon: 'gear' },
    ];
    const tilesHtml = tiles.map((t) => `
      <button type="button" class="home-tile" data-page="${t.page}">
        <span class="home-tile-icon" style="${tileIconStyle(t.color, t.icon)}"></span>
        <span class="home-tile-label">${esc(t.label)}</span>
      </button>
    `).join('');

    content.innerHTML = `
      <div class="home-launcher">
        <div class="home-tiles-grid">${tilesHtml}</div>
      </div>
    `;
    document.querySelectorAll('.home-tile').forEach((tile) => {
      tile.addEventListener('click', () => window.Router.navigateTo(tile.dataset.page));
    });
  },

  async customers() {
    let customersList = [];
    try {
      customersList = await window.API.apiRequest('/customers');
    } catch (_) {
      customersList = [];
    }

    content.innerHTML = pageHeader('إدارة العملاء', 'قائمة كل العملاء وأرصدتهم المستحقة لنا', { page: 'salesHub', label: 'المبيعات' });

    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;max-width:560px;margin-bottom:20px;">
        <h3 style="margin:0 0 16px;font-size:17px;">عميل جديد</h3>
        <div style="display:flex;flex-direction:column;gap:14px;">
          <div class="field">
            <label>اسم العميل</label>
            <input type="text" id="custName" />
          </div>
          <div class="field">
            <label>رقم الهاتف (اختياري)</label>
            <input type="text" id="custPhone" />
          </div>
          <div class="field">
            <label>العنوان (اختياري)</label>
            <input type="text" id="custAddress" />
          </div>
          <div class="field">
            <label>المحافظة (اختياري)</label>
            <input type="text" id="custGovernorate" />
          </div>
          <div class="field">
            <label>سقف الائتمان (اختياري، دينار)</label>
            <input type="number" id="custCreditLimit" min="0" step="1" value="0" />
          </div>
          <div id="newCustMsg" style="font-size:14.5px;"></div>
          <button type="button" class="btn btn-primary" id="newCustSaveBtn">إنشاء العميل</button>
        </div>
      </div>
    `);

    content.insertAdjacentHTML('beforeend', `
      <div class="table-wrap"><table class="data-table">
        <thead><tr><th>الاسم</th><th>الهاتف</th><th>المحافظة</th><th>سقف الائتمان</th><th>الرصيد المستحق</th></tr></thead>
        <tbody>${customersList.length ? customersList.map((c) => `
          <tr>
            <td>${esc(c.name)}</td>
            <td>${esc(c.phone || '—')}</td>
            <td>${esc(c.governorate || '—')}</td>
            <td class="num">${fmtMoney(c.credit_limit)}</td>
            <td class="num" style="color:${Number(c.balance) > 0 ? 'var(--danger)' : 'var(--text-muted)'};">${fmtMoney(c.balance)}</td>
          </tr>
        `).join('') : `<tr><td colspan="5" class="loading-row">لا يوجد عملاء بعد</td></tr>`}</tbody>
      </table></div>
    `);

    document.getElementById('newCustSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('newCustMsg');
      const btn = document.getElementById('newCustSaveBtn');
      msg.textContent = '';
      msg.style.color = '';

      const name = document.getElementById('custName').value.trim();
      if (!name) {
        msg.textContent = 'اسم العميل مطلوب';
        msg.style.color = 'var(--danger)';
        return;
      }
      const creditLimit = document.getElementById('custCreditLimit').value;
      if (creditLimit !== '' && (!Number.isInteger(Number(creditLimit)) || Number(creditLimit) < 0)) {
        msg.textContent = 'سقف الائتمان يجب أن يكون رقمًا صحيحًا (صفر أو أكبر)';
        msg.style.color = 'var(--danger)';
        return;
      }

      btn.disabled = true;
      try {
        await window.API.apiRequest('/customers', {
          method: 'POST',
          body: {
            name,
            phone: document.getElementById('custPhone').value.trim() || null,
            address: document.getElementById('custAddress').value.trim() || null,
            governorate: document.getElementById('custGovernorate').value.trim() || null,
            credit_limit: Number(creditLimit) || 0,
          },
        });
        msg.textContent = 'تم إنشاء العميل بنجاح';
        msg.style.color = 'var(--success)';
        setTimeout(() => pages.customers(), 700);
      } catch (err) {
        msg.textContent = err.message || 'تعذّر إنشاء العميل';
        msg.style.color = 'var(--danger)';
        btn.disabled = false;
      }
    });
  },

  async customerDebts() {
    let customersList = [];
    try {
      customersList = await window.API.apiRequest('/customers');
    } catch (_) {
      customersList = [];
    }
    const debtors = customersList
      .filter((c) => Number(c.balance) > 0)
      .sort((a, b) => Number(b.balance) - Number(a.balance));
    const totalDebt = debtors.reduce((acc, c) => acc + Number(c.balance), 0);

    content.innerHTML = pageHeader('إشعارات دائنة', 'العملاء الذين لهم رصيد مستحق علينا تحصيله، مرتّبين من الأعلى مبلغًا', { page: 'salesHub', label: 'المبيعات' });
    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:18px 20px;max-width:320px;margin-bottom:20px;">
        <div style="font-size:14.5px;color:var(--text-muted);margin-bottom:6px;">إجمالي المستحق من كل العملاء</div>
        <div class="num" style="font-size:24.5px;font-weight:800;color:var(--danger);">${fmtMoney(totalDebt)} د.ع</div>
      </div>
    `);
    content.insertAdjacentHTML('beforeend', `
      <div class="table-wrap"><table class="data-table">
        <thead><tr><th>العميل</th><th>الهاتف</th><th>المبلغ المستحق</th><th></th></tr></thead>
        <tbody>${debtors.length ? debtors.map((c) => `
          <tr>
            <td>${esc(c.name)}</td>
            <td>${esc(c.phone || '—')}</td>
            <td class="num" style="color:var(--danger);font-weight:700;">${fmtMoney(c.balance)}</td>
            <td><button class="btn btn-primary" data-view-customer-invoices="${esc(c.id)}" data-customer-name="${esc(c.name)}" style="padding:4px 10px;font-size:13.5px;">عرض الفواتير المستحقة</button></td>
          </tr>
        `).join('') : `<tr><td colspan="4" class="loading-row">لا توجد ديون مستحقة حاليًا 🎉</td></tr>`}</tbody>
      </table></div>
    `);
  },

  async customerPayments() {
    let customersList = [];
    try {
      customersList = await window.API.apiRequest('/customers');
    } catch (_) {
      customersList = [];
    }

    content.innerHTML = pageHeader('مدفوعات العملاء', 'اختر عميلاً لعرض فواتيره غير المسدَّدة بالكامل، وسدّد أي واحدة منها', { page: 'salesHub', label: 'المبيعات' });

    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;max-width:520px;margin-bottom:20px;">
        <div class="field">
          <label>العميل</label>
          <select id="cpCustomer">
            <option value="">— اختر العميل —</option>
            ${customersList.map((c) => `<option value="${esc(c.id)}">${esc(c.name)} (مستحق: ${fmtMoney(c.balance)})</option>`).join('')}
          </select>
        </div>
      </div>
      <div id="cpInvoicesArea"></div>
    `);

    async function loadCustomerInvoices(customerId) {
      const area = document.getElementById('cpInvoicesArea');
      area.innerHTML = '<div class="loading-row" style="color:var(--text-muted);font-size:14.5px;">جارٍ التحميل...</div>';
      try {
        const allInvoices = await window.API.apiRequest('/sales/invoices', { params: branchParam() });
        const outstanding = allInvoices.filter((inv) => inv.customer_id === customerId && (inv.status === 'UNPAID' || inv.status === 'PARTIALLY_PAID'));
        if (!outstanding.length) {
          area.innerHTML = `<div class="table-wrap"><table class="data-table"><tbody><tr><td class="loading-row">لا توجد فواتير مستحقة لهذا العميل 🎉</td></tr></tbody></table></div>`;
          return;
        }
        const rows = outstanding.map((inv) => `
          <tr>
            <td>${esc(inv.number)}</td>
            <td>${fmtDate(inv.issue_date)}</td>
            <td class="num">${fmtMoney(inv.total)}</td>
            <td class="num" style="color:var(--danger);font-weight:700;">${fmtMoney(Number(inv.total) - Number(inv.paid_amount))}</td>
            <td>${badge(inv.status)}</td>
            <td><button class="btn btn-primary" data-view-invoice="${esc(inv.id)}" style="padding:4px 10px;font-size:13.5px;">عرض التفاصيل والتسديد</button></td>
          </tr>
        `).join('');
        area.innerHTML = `
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>رقم الفاتورة</th><th>التاريخ</th><th>الإجمالي</th><th>المتبقي</th><th>الحالة</th><th></th></tr></thead>
            <tbody>${rows}</tbody>
          </table></div>
        `;
      } catch (err) {
        area.innerHTML = `<div style="color:var(--danger);font-size:14.5px;">تعذّر جلب فواتير العميل</div>`;
      }
    }

    document.getElementById('cpCustomer').addEventListener('change', () => {
      const customerId = document.getElementById('cpCustomer').value;
      if (customerId) loadCustomerInvoices(customerId);
      else document.getElementById('cpInvoicesArea').innerHTML = '';
    });

    // لو جينا من زر "عرض الفواتير المستحقة" بصفحة "إشعارات دائنة"، نحدّد نفس العميل تلقائيًا
    if (pendingCustomerId) {
      document.getElementById('cpCustomer').value = pendingCustomerId;
      loadCustomerInvoices(pendingCustomerId);
      pendingCustomerId = '';
    }
  },

  async salesSettings() {
    content.innerHTML = pageHeader('إعدادات المبيعات', 'إعدادات عامة لسير عمل المبيعات - قيد الإضافة تدريجيًا', { page: 'salesHub', label: 'المبيعات' });
    content.insertAdjacentHTML('beforeend', noteBox('هذي الصفحة قيد البناء. لو عندك إعدادات محددة تحتاجها (مثلاً: حد ائتمان افتراضي، سياسة خصم افتراضية...)، أخبرني وأبنيها بخطوة قادمة.'));
  },

  async purchases() {
    let branchesList = [];
    let productsList = [];
    let suppliersList = [];
    try {
      branchesList = await window.API.apiRequest('/branches');
    } catch (_) {
      branchesList = [];
    }
    try {
      productsList = await window.API.apiRequest('/products');
    } catch (_) {
      productsList = [];
    }
    try {
      suppliersList = await window.API.apiRequest('/purchases/suppliers');
    } catch (_) {
      suppliersList = [];
    }

    const ordersTableHtml = await renderTable({
      endpoint: '/purchases/orders',
      params: branchParam(),
      emptyText: 'لا توجد أوامر شراء',
      enrich: async (rows) => { await getSuppliersMap(); },
      columns: [
        { label: 'رقم الأمر', key: 'number' },
        { label: 'المورّد', render: (r) => esc((nameCache.suppliers || {})[r.supplier_id] || r.supplier_id) },
        { label: 'التاريخ', render: (r) => fmtDate(r.order_date) },
        { label: 'الخصم', render: (r) => `<span class="num">${fmtMoney(r.discount)}</span>` },
        { label: 'الإجمالي', render: (r) => `<span class="num">${fmtMoney(r.total)}</span>` },
        { label: 'الحالة', render: (r) => badge(r.status) },
        {
          label: '',
          render: (r) => (r.status === 'DRAFT'
            ? `<button class="btn btn-primary" data-receive-po="${esc(r.id)}" style="padding:4px 10px;font-size:13.5px;">استلام</button> <button class="btn btn-ghost" data-cancel-po="${esc(r.id)}" style="padding:4px 10px;font-size:13.5px;">إلغاء</button> `
            : '')
            + `<button class="btn btn-ghost" data-view-po="${esc(r.id)}" style="padding:4px 10px;font-size:13.5px;">عرض التفاصيل</button> <button class="btn btn-ghost" data-print-po="${esc(r.id)}" data-print-po-number="${esc(r.number)}" style="padding:4px 10px;font-size:13.5px;">طباعة PDF</button>`,
        },
      ],
    });

    content.innerHTML = pageHeader('المشتريات', 'أوامر الشراء وحالتها — الاستلام يزيد المخزون ويحدّث كلفة المنتج بالمتوسط المرجّح', { page: 'purchasesHub', label: 'المشتريات' });

    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;max-width:760px;margin-bottom:20px;">
        <h3 style="margin:0 0 16px;font-size:17px;">أمر شراء جديد</h3>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px 20px;margin-bottom:16px;">
          <div class="field">
            <label>الفرع</label>
            <select id="poBranch">
              <option value="">— اختر الفرع —</option>
              ${branchesList.map((b) => `<option value="${esc(b.id)}">${esc(b.name)}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>المخزن</label>
            <select id="poWarehouse" disabled>
              <option value="">— اختر الفرع أولاً —</option>
            </select>
          </div>
          <div class="field">
            <label>المورّد</label>
            <select id="poSupplier">
              <option value="">— اختر المورّد —</option>
              ${suppliersList.map((s) => `<option value="${esc(s.id)}">${esc(s.name)}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>أو أدخل اسم مورّد جديد</label>
            <input type="text" id="poNewSupplierName" placeholder="مثلاً: شركة التجهيزات الطبية" />
          </div>
          <div class="field">
            <label>تاريخ الأمر</label>
            <input type="date" id="poOrderDate" value="${new Date().toISOString().slice(0, 10)}" />
          </div>
        </div>

        <div class="field" style="margin-bottom:16px;">
          <label>الأصناف</label>
          <div style="display:grid;grid-template-columns:2fr 1fr 1fr 1fr auto;gap:8px;padding:0 2px 6px;">
            <span style="font-size:14.5px;color:var(--text);font-weight:700;">الصنف</span>
            <span style="font-size:14.5px;color:var(--text);font-weight:700;">الكمية</span>
            <span style="font-size:14.5px;color:var(--text);font-weight:700;">سعر التكلفة</span>
            <span style="font-size:14.5px;color:var(--text);font-weight:700;text-align:center;">المجموع</span>
            <span></span>
          </div>
          <div id="poItemsContainer"></div>
          <button type="button" class="btn btn-ghost" id="poAddItemBtn" style="align-self:flex-start;padding:6px 14px;font-size:14.5px;">+ إضافة صنف</button>
        </div>

        <div style="display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:14px 20px;margin-bottom:16px;">
          <div class="field">
            <label>الإجمالي الفرعي</label>
            <div id="poSubtotal" class="num" style="padding:12px 14px;font-weight:700;">0</div>
          </div>
          <div class="field">
            <label>مبلغ الخصم (اختياري)</label>
            <input type="number" id="poDiscount" min="0" step="1" value="0" />
          </div>
          <div class="field">
            <label>مصاريف الشحن (اختياري)</label>
            <input type="number" id="poShipping" min="0" step="1" value="0" />
          </div>
          <div class="field">
            <label>الإجمالي الكلي</label>
            <div id="poGrandTotal" class="num" style="padding:12px 14px;font-weight:700;color:var(--accent);">0</div>
          </div>
        </div>
        <div class="field" style="margin-bottom:16px;">
          <label>ملاحظات (اختياري)</label>
          <input type="text" id="poNote" placeholder="مثلاً: تسليم خلال أسبوع، دفعة أولى نقدًا..." />
        </div>

        <div class="card" style="padding:16px;margin-bottom:16px;background:var(--surface-2);">
          <div class="field" style="flex-direction:row;align-items:center;gap:10px;margin-bottom:10px;">
            <input type="checkbox" id="poReceiveImmediately" style="width:auto;" />
            <label for="poReceiveImmediately" style="margin:0;cursor:pointer;">استلام فوري عند الإنشاء (يزيد المخزون وينشئ القيد المحاسبي مباشرة، بدل خطوتين منفصلتين)</label>
          </div>
          <div id="poPayImmediatelyWrap" style="display:none;padding-right:24px;">
            <div class="field" style="flex-direction:row;align-items:center;gap:10px;margin-bottom:10px;">
              <input type="checkbox" id="poPayImmediately" style="width:auto;" />
              <label for="poPayImmediately" style="margin:0;cursor:pointer;">تم الدفع بالفعل للمورّد (يسجّل دفعة فورية بدل ما تروح لاحقًا لصفحة "مدفوعات الموردين")</label>
            </div>
            <div id="poPayDetailsWrap" style="display:none;grid-template-columns:1fr 1fr;gap:10px;">
              <div class="field">
                <label>طريقة الدفع</label>
                <select id="poPayMethod">
                  <option value="CASH">نقدي</option>
                  <option value="BANK_TRANSFER">حوالة بنكية</option>
                </select>
              </div>
              <div class="field">
                <label>المبلغ المدفوع (افتراضيًا الإجمالي الكلي)</label>
                <input type="number" id="poPayAmount" min="1" step="1" />
              </div>
            </div>
          </div>
        </div>

        <div id="newPoMsg" style="font-size:14.5px;margin-top:10px;"></div>
        <button type="button" class="btn btn-primary" id="newPoSaveBtn" style="margin-top:10px;">إنشاء أمر الشراء</button>
      </div>
    `);

    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:14px 20px;margin-bottom:16px;">
        <div style="display:grid;grid-template-columns:repeat(auto-fit, minmax(180px, 1fr));gap:14px;margin-bottom:10px;">
          <div class="field">
            <label>رقم أمر الشراء</label>
            <input type="text" id="poSearchNumber" placeholder="مثلاً: PO-2026-0007" />
          </div>
          <div class="field">
            <label>اسم المورّد</label>
            <input type="text" id="poSearchSupplier" placeholder="مثلاً: شركة..." />
          </div>
          <div class="field">
            <label>من تاريخ</label>
            <input type="date" id="poSearchDateFrom" />
          </div>
          <div class="field">
            <label>إلى تاريخ</label>
            <input type="date" id="poSearchDateTo" />
          </div>
          <div class="field">
            <label>أقل مبلغ</label>
            <input type="number" id="poSearchAmountMin" min="0" step="1" />
          </div>
          <div class="field">
            <label>أعلى مبلغ</label>
            <input type="number" id="poSearchAmountMax" min="0" step="1" />
          </div>
        </div>
        <div style="display:flex;gap:10px;">
          <button type="button" class="btn btn-primary" id="poSearchBtn">بحث</button>
          <button type="button" class="btn btn-ghost" id="poSearchResetBtn">عرض الكل</button>
        </div>
      </div>
    `);
    content.insertAdjacentHTML('beforeend', `<div id="poTableWrap">${ordersTableHtml}</div>`);

    function poColumns() {
      return [
        { label: 'رقم الأمر', key: 'number' },
        { label: 'المورّد', render: (r) => esc((nameCache.suppliers || {})[r.supplier_id] || r.supplier_id) },
        { label: 'التاريخ', render: (r) => fmtDate(r.order_date) },
        { label: 'الخصم', render: (r) => `<span class="num">${fmtMoney(r.discount)}</span>` },
        { label: 'الإجمالي', render: (r) => `<span class="num">${fmtMoney(r.total)}</span>` },
        { label: 'الحالة', render: (r) => badge(r.status) },
        {
          label: '',
          render: (r) => (r.status === 'DRAFT'
            ? `<button class="btn btn-primary" data-receive-po="${esc(r.id)}" style="padding:4px 10px;font-size:13.5px;">استلام</button> <button class="btn btn-ghost" data-cancel-po="${esc(r.id)}" style="padding:4px 10px;font-size:13.5px;">إلغاء</button> `
            : '')
            + `<button class="btn btn-ghost" data-view-po="${esc(r.id)}" style="padding:4px 10px;font-size:13.5px;">عرض التفاصيل</button> <button class="btn btn-ghost" data-print-po="${esc(r.id)}" data-print-po-number="${esc(r.number)}" style="padding:4px 10px;font-size:13.5px;">طباعة PDF</button>`,
        },
      ];
    }

    document.getElementById('poSearchBtn').addEventListener('click', async () => {
      const number = document.getElementById('poSearchNumber').value.trim();
      const supplierName = document.getElementById('poSearchSupplier').value.trim();
      const dateFrom = document.getElementById('poSearchDateFrom').value;
      const dateTo = document.getElementById('poSearchDateTo').value;
      const amountMin = document.getElementById('poSearchAmountMin').value;
      const amountMax = document.getElementById('poSearchAmountMax').value;
      const hasFilter = number || supplierName || dateFrom || dateTo || amountMin || amountMax;
      const wrap = document.getElementById('poTableWrap');
      wrap.innerHTML = '<div class="note-box">جارٍ البحث...</div>';
      const html = await renderTable({
        endpoint: '/purchases/orders',
        params: {
          ...branchParam(),
          number: number || undefined,
          supplier_name: supplierName || undefined,
          date_from: dateFrom || undefined,
          date_to: dateTo || undefined,
          amount_min: amountMin || undefined,
          amount_max: amountMax || undefined,
        },
        emptyText: hasFilter ? 'لا توجد أوامر شراء تطابق معايير البحث' : 'لا توجد أوامر شراء',
        enrich: async () => { await getSuppliersMap(); },
        columns: poColumns(),
      });
      wrap.innerHTML = html;
    });

    document.getElementById('poSearchResetBtn').addEventListener('click', () => {
      document.getElementById('poSearchNumber').value = '';
      document.getElementById('poSearchSupplier').value = '';
      document.getElementById('poSearchDateFrom').value = '';
      document.getElementById('poSearchDateTo').value = '';
      document.getElementById('poSearchAmountMin').value = '';
      document.getElementById('poSearchAmountMax').value = '';
      document.getElementById('poSearchBtn').click();
    });

    // ---------- أصناف أمر الشراء (نفس نمط فاتورة البيع: جدول ديناميكي بالإضافة/الحذف) ----------
    let poRowCounter = 0;

    function poRowTemplate(rowId) {
      return `
        <div class="po-item-row-wrap" data-row-id="${rowId}" style="margin-bottom:8px;">
          <div class="po-item-row" style="display:grid;grid-template-columns:2fr 1fr 1fr 1fr auto;gap:8px;align-items:center;">
            <div class="po-item-product-combo" style="position:relative;">
              <input type="text" class="po-item-product-search" placeholder="اكتب اسم الصنف للبحث..." autocomplete="off" />
              <input type="hidden" class="po-item-product-id" value="" />
              <div class="po-item-suggestions" style="display:none;position:absolute;top:calc(100% + 4px);right:0;left:0;z-index:80;background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);max-height:230px;overflow:auto;box-shadow:var(--shadow);"></div>
            </div>
            <input type="number" class="po-item-qty" placeholder="الكمية" min="1" step="1" value="1" />
            <input type="number" class="po-item-cost" placeholder="سعر التكلفة" min="0" step="1" />
            <span class="po-item-line-total num" style="text-align:center;font-weight:700;">0</span>
            <button type="button" class="btn btn-ghost po-item-remove" style="padding:6px 10px;">✕</button>
          </div>
          <div class="po-item-info" style="font-size:13px;color:var(--text-muted);margin-top:3px;"></div>
          <input type="text" class="po-item-description" placeholder="وصف/ملاحظة إضافية لهذا الصنف (اختياري)" style="margin-top:6px;font-size:14px;padding:6px 10px;" />
          <div class="po-item-newproduct-fields" style="display:none;grid-template-columns:1fr 1fr 1fr;gap:8px;margin-top:8px;padding:10px;background:var(--surface-2);border-radius:var(--radius);">
            <input type="text" class="po-item-new-name" placeholder="اسم الصنف الجديد" />
            <input type="text" class="po-item-new-sku" placeholder="الكود (SKU)" />
            <input type="number" class="po-item-new-sellprice" placeholder="سعر البيع المبدئي" min="0" step="1" />
          </div>
        </div>
      `;
    }

    // بحث بادئة (يبدأ بنفس الأحرف) بالاسم - يرجّع أقصى 8 نتائج، عشان قائمة تصل لآلاف الأصناف تبقى عملية
    function searchProducts(query) {
      const q = query.trim().toLowerCase();
      if (!q) return [];
      return productsList.filter((p) => (p.name || '').toLowerCase().startsWith(q)).slice(0, 8);
    }

    // تطبيق صنف مختار فعليًا على الصف: تعبئة الحقل المخفي + سطر المعلومات + سعر التكلفة، وإخفاء لوحتي الاقتراحات والصنف الجديد
    function applyExistingProduct(wrap, product) {
      wrap.querySelector('.po-item-product-id').value = product.id;
      wrap.querySelector('.po-item-product-search').value = `${product.name} (${product.sku})`;
      wrap.querySelector('.po-item-suggestions').style.display = 'none';
      wrap.querySelector('.po-item-newproduct-fields').style.display = 'none';
      const infoDiv = wrap.querySelector('.po-item-info');
      const parts = [`الكود: ${product.sku}`];
      // cost_price يُرجعه الباك إند فقط للأدوار المخوّلة - يظهر هنا تلقائيًا حصريًا لهم
      if (product.cost_price !== undefined && product.cost_price !== null) {
        parts.push(`آخر سعر تكلفة: ${fmtMoney(product.cost_price)}`);
        wrap.querySelector('.po-item-cost').value = Math.round(Number(product.cost_price));
      }
      infoDiv.textContent = parts.join(' | ');
    }

    // يفتح لوحة "صنف جديد" تلقائيًا لما ما نلقى أي تطابق، مع تنبيه واضح وتعبئة الاسم المكتوب مسبقًا
    function openNewProductPanel(wrap, typedName) {
      wrap.querySelector('.po-item-product-id').value = '';
      wrap.querySelector('.po-item-suggestions').style.display = 'none';
      wrap.querySelector('.po-item-newproduct-fields').style.display = 'grid';
      wrap.querySelector('.po-item-new-name').value = typedName;
      wrap.querySelector('.po-item-info').innerHTML = `<span style="color:var(--warning);">⚠ ما لقينا صنف بهذا الاسم — عبّي بياناته أدناه لإضافته كصنف جديد</span>`;
    }

    function addPoRow() {
      poRowCounter += 1;
      document.getElementById('poItemsContainer').insertAdjacentHTML('beforeend', poRowTemplate(poRowCounter));
    }

    function recalcPoTotal() {
      let subtotal = 0;
      document.querySelectorAll('.po-item-row').forEach((row) => {
        const qty = Number(row.querySelector('.po-item-qty').value) || 0;
        const cost = Number(row.querySelector('.po-item-cost').value) || 0;
        const lineTotal = qty * cost;
        row.querySelector('.po-item-line-total').textContent = fmtMoney(lineTotal);
        subtotal += lineTotal;
      });
      const discount = Number(document.getElementById('poDiscount').value) || 0;
      const shipping = Number(document.getElementById('poShipping').value) || 0;
      document.getElementById('poSubtotal').textContent = fmtMoney(subtotal);
      document.getElementById('poGrandTotal').textContent = fmtMoney(Math.max(subtotal - discount + shipping, 0));
    }

    addPoRow();

    document.getElementById('poItemsContainer').addEventListener('input', (e) => {
      if (e.target.classList.contains('po-item-qty') || e.target.classList.contains('po-item-cost')) {
        recalcPoTotal();
      }
      if (e.target.classList.contains('po-item-product-search')) {
        const wrap = e.target.closest('.po-item-row-wrap');
        const suggestBox = wrap.querySelector('.po-item-suggestions');
        wrap.querySelector('.po-item-product-id').value = ''; // أي كتابة جديدة تُلغي الاختيار السابق لحد ما يُختار من جديد
        wrap.querySelector('.po-item-info').textContent = '';

        const query = e.target.value;
        if (!query.trim()) {
          suggestBox.style.display = 'none';
          wrap.querySelector('.po-item-newproduct-fields').style.display = 'none';
          return;
        }

        const matches = searchProducts(query);
        if (matches.length) {
          wrap.querySelector('.po-item-newproduct-fields').style.display = 'none';
          suggestBox.innerHTML = matches.map((p) => `
            <div class="po-item-suggestion" data-product-id="${esc(p.id)}" style="padding:9px 12px;cursor:pointer;border-bottom:1px solid var(--border);font-size:14.5px;">
              ${esc(p.name)} <span style="color:var(--text-muted);">(${esc(p.sku)})</span>
            </div>
          `).join('');
          suggestBox.style.display = 'block';
        } else if (query.trim().length >= 2) {
          // ما فيه أي تطابق - نفتح تلقائيًا لوحة "صنف جديد" مع تنبيه، بدل ما نسيب المستخدم يدور بنفسه
          suggestBox.style.display = 'none';
          openNewProductPanel(wrap, query.trim());
        }
      }
    });

    // إخفاء قائمة الاقتراحات لما يخرج الفوكس (بتأخير بسيط يسمح لحدث الضغط بالأسفل يوصل أول)
    document.getElementById('poItemsContainer').addEventListener('focusout', (e) => {
      if (e.target.classList.contains('po-item-product-search')) {
        const wrap = e.target.closest('.po-item-row-wrap');
        setTimeout(() => {
          wrap.querySelector('.po-item-suggestions').style.display = 'none';
        }, 150);
      }
    });

    document.getElementById('poItemsContainer').addEventListener('click', (e) => {
      const suggestion = e.target.closest('.po-item-suggestion');
      if (suggestion) {
        const wrap = suggestion.closest('.po-item-row-wrap');
        const product = productsList.find((p) => p.id === suggestion.dataset.productId);
        if (product) applyExistingProduct(wrap, product);
        return;
      }
      if (e.target.classList.contains('po-item-remove')) {
        const wraps = document.querySelectorAll('.po-item-row-wrap');
        if (wraps.length <= 1) return;
        e.target.closest('.po-item-row-wrap').remove();
        recalcPoTotal();
      }
    });
    document.getElementById('poAddItemBtn').addEventListener('click', addPoRow);
    document.getElementById('poDiscount').addEventListener('input', recalcPoTotal);
    document.getElementById('poShipping').addEventListener('input', recalcPoTotal);

    // خانة "استلام فوري" تتحكم بظهور خانة "تم الدفع بالفعل" (لأن الدفع يتطلب استلام فعلي أولاً محاسبيًا)
    document.getElementById('poReceiveImmediately').addEventListener('change', (e) => {
      document.getElementById('poPayImmediatelyWrap').style.display = e.target.checked ? 'block' : 'none';
      if (!e.target.checked) {
        document.getElementById('poPayImmediately').checked = false;
        document.getElementById('poPayDetailsWrap').style.display = 'none';
      }
    });
    document.getElementById('poPayImmediately').addEventListener('change', (e) => {
      document.getElementById('poPayDetailsWrap').style.display = e.target.checked ? 'grid' : 'none';
      if (e.target.checked) {
        const grandTotalText = document.getElementById('poGrandTotal').textContent.replace(/,/g, '');
        document.getElementById('poPayAmount').value = grandTotalText;
      }
    });

    document.getElementById('poBranch').addEventListener('change', async () => {
      const branchId = document.getElementById('poBranch').value;
      const whSelect = document.getElementById('poWarehouse');
      whSelect.innerHTML = '<option value="">جارٍ التحميل...</option>';
      whSelect.disabled = true;
      if (!branchId) {
        whSelect.innerHTML = '<option value="">— اختر الفرع أولاً —</option>';
        return;
      }
      try {
        const warehouses = await window.API.apiRequest(`/branches/${branchId}/warehouses`);
        if (!warehouses.length) {
          whSelect.innerHTML = '<option value="">لا توجد مخازن لهذا الفرع</option>';
          return;
        }
        whSelect.innerHTML = warehouses.map((w) => `<option value="${esc(w.id)}">${esc(w.name)}</option>`).join('');
        whSelect.disabled = false;
      } catch (err) {
        whSelect.innerHTML = `<option value="">تعذّر جلب المخازن</option>`;
      }
    });

    document.getElementById('newPoSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('newPoMsg');
      const btn = document.getElementById('newPoSaveBtn');
      msg.textContent = '';
      msg.style.color = '';

      const branchId = document.getElementById('poBranch').value;
      const warehouseId = document.getElementById('poWarehouse').value;

      if (!branchId || !warehouseId) {
        msg.textContent = 'يجب اختيار الفرع والمخزن';
        msg.style.color = 'var(--danger)';
        return;
      }

      const items = []; // كل عنصر: {productId} أو {newProduct: {...}} - نحسم أيهما وقت الحفظ الفعلي بالأسفل
      const wraps = document.querySelectorAll('.po-item-row-wrap');
      for (const wrap of wraps) {
        const productId = wrap.querySelector('.po-item-product-id').value;
        const searchText = wrap.querySelector('.po-item-product-search').value.trim();
        const qty = wrap.querySelector('.po-item-qty').value;
        const cost = wrap.querySelector('.po-item-cost').value;
        const description = wrap.querySelector('.po-item-description').value.trim() || null;
        // صنف جديد = ما فيه معرّف صنف موجود مُختار، بس فيه نص مكتوب أو لوحة الصنف الجديد ظاهرة ومُعبّاة
        const newFieldsVisible = wrap.querySelector('.po-item-newproduct-fields').style.display !== 'none';
        const isNewProduct = !productId && newFieldsVisible;

        if (!productId && !searchText && !qty && !cost) continue; // صف فاضي تمامًا - يُتجاهل بصمت
        if (!productId && !isNewProduct) {
          msg.textContent = 'يجب اختيار صنف من القائمة أو تعبئة بيانات صنف جديد لكل صف مُعبَّى';
          msg.style.color = 'var(--danger)';
          return;
        }
        if (!qty || Number(qty) <= 0 || !Number.isInteger(Number(qty))) {
          msg.textContent = 'الكمية يجب أن تكون رقمًا صحيحًا أكبر من صفر لكل صنف';
          msg.style.color = 'var(--danger)';
          return;
        }
        if (cost === '' || Number(cost) < 0 || !Number.isInteger(Number(cost))) {
          msg.textContent = 'سعر التكلفة يجب أن يكون رقمًا صحيحًا لكل صنف';
          msg.style.color = 'var(--danger)';
          return;
        }

        if (isNewProduct) {
          const newName = wrap.querySelector('.po-item-new-name').value.trim();
          const newSku = wrap.querySelector('.po-item-new-sku').value.trim();
          const newSellPrice = wrap.querySelector('.po-item-new-sellprice').value;
          if (!newName || !newSku) {
            msg.textContent = 'اسم الصنف الجديد والكود (SKU) مطلوبان لكل صنف جديد بالجدول';
            msg.style.color = 'var(--danger)';
            return;
          }
          if (newSellPrice === '' || !Number.isInteger(Number(newSellPrice)) || Number(newSellPrice) < 0) {
            msg.textContent = 'سعر البيع المبدئي للصنف الجديد يجب أن يكون رقمًا صحيحًا';
            msg.style.color = 'var(--danger)';
            return;
          }
          items.push({
            isNew: true,
            newProduct: { name: newName, sku: newSku, sell_price: Number(newSellPrice), cost_price: Number(cost) },
            quantity: Number(qty),
            unit_cost: Number(cost),
            description,
          });
        } else {
          items.push({ isNew: false, product_id: productId, quantity: Number(qty), unit_cost: Number(cost), description });
        }
      }

      if (!items.length) {
        msg.textContent = 'أضف صنفًا واحدًا على الأقل';
        msg.style.color = 'var(--danger)';
        return;
      }

      const discountValue = document.getElementById('poDiscount').value;
      if (discountValue === '' || Number(discountValue) < 0 || !Number.isInteger(Number(discountValue))) {
        msg.textContent = 'مبلغ الخصم يجب أن يكون رقمًا صحيحًا (صفر أو أكبر)';
        msg.style.color = 'var(--danger)';
        return;
      }

      const shippingValue = document.getElementById('poShipping').value;
      if (shippingValue === '' || Number(shippingValue) < 0 || !Number.isInteger(Number(shippingValue))) {
        msg.textContent = 'مصاريف الشحن يجب أن تكون رقمًا صحيحًا (صفر أو أكبر)';
        msg.style.color = 'var(--danger)';
        return;
      }

      const receiveImmediately = document.getElementById('poReceiveImmediately').checked;
      const payImmediately = document.getElementById('poPayImmediately').checked;
      let payAmount = null;
      if (payImmediately) {
        const payAmountValue = document.getElementById('poPayAmount').value;
        if (!payAmountValue || Number(payAmountValue) <= 0 || !Number.isInteger(Number(payAmountValue))) {
          msg.textContent = 'مبلغ الدفعة الفورية يجب أن يكون رقمًا صحيحًا أكبر من صفر';
          msg.style.color = 'var(--danger)';
          return;
        }
        payAmount = Number(payAmountValue);
      }

      btn.disabled = true;
      try {
        let supplierId = document.getElementById('poSupplier').value || null;
        const newSupplierName = document.getElementById('poNewSupplierName').value.trim();
        if (newSupplierName) {
          const newSupplier = await window.API.apiRequest('/purchases/suppliers', {
            method: 'POST',
            body: { name: newSupplierName },
          });
          supplierId = newSupplier.id;
        }
        if (!supplierId) {
          msg.textContent = 'يجب اختيار مورّد أو إدخال اسم مورّد جديد';
          msg.style.color = 'var(--danger)';
          btn.disabled = false;
          return;
        }

        // ننشئ أي أصناف جديدة أولاً (كل صنف على حدة)، ونستبدلها بمعرّفها الحقيقي بقائمة الأصناف النهائية
        const finalItems = [];
        for (const it of items) {
          if (it.isNew) {
            const created = await window.API.apiRequest('/products', {
              method: 'POST',
              body: it.newProduct,
            });
            finalItems.push({ product_id: created.id, quantity: it.quantity, unit_cost: it.unit_cost, description: it.description });
          } else {
            finalItems.push({ product_id: it.product_id, quantity: it.quantity, unit_cost: it.unit_cost, description: it.description });
          }
        }

        const orderDateValue = document.getElementById('poOrderDate').value;

        await window.API.apiRequest('/purchases/orders', {
          method: 'POST',
          body: {
            branch_id: branchId,
            warehouse_id: warehouseId,
            supplier_id: supplierId,
            discount: Number(discountValue),
            shipping: Number(shippingValue),
            note: document.getElementById('poNote').value.trim() || null,
            order_date: orderDateValue ? new Date(orderDateValue).toISOString() : null,
            receive_immediately: receiveImmediately,
            pay_immediately: payImmediately,
            payment_method: payImmediately ? document.getElementById('poPayMethod').value : 'CASH',
            payment_amount: payAmount,
            items: finalItems,
          },
        });
        msg.textContent = receiveImmediately
          ? 'تم إنشاء أمر الشراء واستلامه بنجاح' + (payImmediately ? ' مع تسجيل الدفعة' : '')
          : 'تم إنشاء أمر الشراء بنجاح (كمسودة - لازم "استلام" لتحديث المخزون)';
        msg.style.color = 'var(--success)';
        setTimeout(() => pages.purchases(), 900);
      } catch (err) {
        msg.textContent = err.message || 'تعذّر إنشاء أمر الشراء';
        msg.style.color = 'var(--danger)';
        btn.disabled = false;
      }
    });
  },

  async suppliers() {
    let suppliersList = [];
    try {
      suppliersList = await window.API.apiRequest('/purchases/suppliers');
    } catch (_) {
      suppliersList = [];
    }

    const suppliersTableHtml = `
      <div class="table-wrap"><table class="data-table">
        <thead><tr><th>الاسم</th><th>الهاتف</th><th>البريد</th><th>العنوان</th><th>الرصيد المستحق</th><th></th></tr></thead>
        <tbody>${suppliersList.length ? suppliersList.map((s) => `
          <tr>
            <td>${esc(s.name)}</td>
            <td>${esc(s.phone || '—')}</td>
            <td>${esc(s.email || '—')}</td>
            <td>${esc(s.address || '—')}</td>
            <td class="num" style="white-space:nowrap;color:${Number(s.balance) > 0 ? 'var(--danger)' : 'var(--text-muted)'};">${fmtMoney(s.balance)}</td>
            <td><button class="btn btn-ghost" data-view-supplier="${esc(s.id)}" data-supplier-name="${esc(s.name)}" style="padding:4px 10px;font-size:13.5px;">سجل الدفعات</button></td>
          </tr>
        `).join('') : `<tr><td colspan="6" class="loading-row">لا يوجد موردون بعد</td></tr>`}</tbody>
      </table></div>
    `;

    content.innerHTML = pageHeader('إدارة الموردين', 'قائمة كل الموردين وأرصدتهم المستحقة', { page: 'purchasesHub', label: 'المشتريات' });

    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;max-width:520px;margin-bottom:20px;">
        <h3 style="margin:0 0 16px;font-size:17px;">مورّد جديد</h3>
        <div style="display:flex;flex-direction:column;gap:14px;">
          <div class="field">
            <label>اسم المورّد</label>
            <input type="text" id="supName" />
          </div>
          <div class="field">
            <label>رقم الهاتف (اختياري)</label>
            <input type="text" id="supPhone" />
          </div>
          <div class="field">
            <label>البريد الإلكتروني (اختياري)</label>
            <input type="email" id="supEmail" />
          </div>
          <div class="field">
            <label>العنوان (اختياري)</label>
            <input type="text" id="supAddress" />
          </div>
          <div id="newSupMsg" style="font-size:14.5px;"></div>
          <button type="button" class="btn btn-primary" id="newSupSaveBtn">إنشاء المورّد</button>
        </div>
      </div>
    `);
    content.insertAdjacentHTML('beforeend', suppliersTableHtml);

    document.getElementById('newSupSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('newSupMsg');
      const btn = document.getElementById('newSupSaveBtn');
      msg.textContent = '';
      msg.style.color = '';

      const name = document.getElementById('supName').value.trim();
      if (!name) {
        msg.textContent = 'اسم المورّد مطلوب';
        msg.style.color = 'var(--danger)';
        return;
      }

      btn.disabled = true;
      try {
        await window.API.apiRequest('/purchases/suppliers', {
          method: 'POST',
          body: {
            name,
            phone: document.getElementById('supPhone').value.trim() || null,
            email: document.getElementById('supEmail').value.trim() || null,
            address: document.getElementById('supAddress').value.trim() || null,
          },
        });
        msg.textContent = 'تم إنشاء المورّد بنجاح';
        msg.style.color = 'var(--success)';
        setTimeout(() => pages.suppliers(), 700);
      } catch (err) {
        msg.textContent = err.message || 'تعذّر إنشاء المورّد';
        msg.style.color = 'var(--danger)';
        btn.disabled = false;
      }
    });
  },

  async supplierDebts() {
    let suppliersList = [];
    try {
      suppliersList = await window.API.apiRequest('/purchases/suppliers');
    } catch (_) {
      suppliersList = [];
    }
    const debtors = suppliersList
      .filter((s) => Number(s.balance) > 0)
      .sort((a, b) => Number(b.balance) - Number(a.balance));

    const totalDebt = debtors.reduce((acc, s) => acc + Number(s.balance), 0);

    content.innerHTML = pageHeader('إشعارات مدينة', 'الموردون الذين لهم رصيد مستحق الدفع علينا، مرتّبين من الأعلى مبلغًا', { page: 'purchasesHub', label: 'المشتريات' });
    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:18px 20px;max-width:320px;margin-bottom:20px;">
        <div style="font-size:14.5px;color:var(--text-muted);margin-bottom:6px;">إجمالي المستحق لكل الموردين</div>
        <div class="num" style="font-size:24.5px;font-weight:800;color:var(--danger);">${fmtMoney(totalDebt)} د.ع</div>
      </div>
    `);
    content.insertAdjacentHTML('beforeend', `
      <div class="table-wrap"><table class="data-table">
        <thead><tr><th>المورّد</th><th>الهاتف</th><th>المبلغ المستحق</th><th></th></tr></thead>
        <tbody>${debtors.length ? debtors.map((s) => `
          <tr>
            <td>${esc(s.name)}</td>
            <td>${esc(s.phone || '—')}</td>
            <td class="num" style="white-space:nowrap;color:var(--danger);font-weight:700;">${fmtMoney(s.balance)}</td>
            <td><button class="btn btn-primary" data-pay-supplier="${esc(s.id)}" data-pay-supplier-name="${esc(s.name)}" data-pay-supplier-balance="${esc(s.balance)}" style="padding:4px 10px;font-size:13.5px;">تسديد</button></td>
          </tr>
        `).join('') : `<tr><td colspan="4" class="loading-row">لا توجد ديون مستحقة حاليًا 🎉</td></tr>`}</tbody>
      </table></div>
    `);
  },

  async supplierPayments() {
    let suppliersList = [];
    try {
      suppliersList = await window.API.apiRequest('/purchases/suppliers');
    } catch (_) {
      suppliersList = [];
    }
    let branchesList = [];
    try {
      branchesList = await window.API.apiRequest('/branches');
    } catch (_) {
      branchesList = [];
    }

    content.innerHTML = pageHeader('مدفوعات الموردين', 'تسجيل دفعة جديدة لأي مورّد، أو استعراض سجل دفعاته السابقة', { page: 'purchasesHub', label: 'المشتريات' });

    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;max-width:560px;">
        <h3 style="margin:0 0 16px;font-size:17px;">تسديد دفعة لمورّد</h3>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px;">
          <div class="field">
            <label>المورّد</label>
            <select id="spSupplier">
              <option value="">— اختر المورّد —</option>
              ${suppliersList.map((s) => `<option value="${esc(s.id)}" data-balance="${esc(s.balance)}">${esc(s.name)} (مستحق: ${fmtMoney(s.balance)})</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>الفرع</label>
            <select id="spBranch">
              <option value="">— اختر الفرع —</option>
              ${branchesList.map((b) => `<option value="${esc(b.id)}">${esc(b.name)}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>المبلغ (دينار)</label>
            <input type="number" id="spAmount" min="1" step="1" />
          </div>
          <div class="field">
            <label>طريقة الدفع</label>
            <select id="spMethod">
              <option value="CASH">نقدي</option>
              <option value="BANK_TRANSFER">حوالة بنكية</option>
            </select>
          </div>
        </div>
        <div class="field" style="margin-bottom:14px;">
          <label>ملاحظات (اختياري)</label>
          <input type="text" id="spNote" />
        </div>
        <div id="spMsg" style="font-size:14.5px;margin-bottom:10px;"></div>
        <button type="button" class="btn btn-primary" id="spSaveBtn">تسجيل الدفعة</button>
      </div>
    `);

    // لو جينا من زر "تسديد" بصفحة "إشعارات مدينة"، نحدّد نفس المورّد تلقائيًا ونعبّي أقصى مبلغ مقترح
    if (pendingSupplierPaymentId) {
      const supSelect = document.getElementById('spSupplier');
      supSelect.value = pendingSupplierPaymentId;
      const opt = supSelect.options[supSelect.selectedIndex];
      if (opt) document.getElementById('spAmount').value = Math.round(Number(opt.dataset.balance || 0));
      pendingSupplierPaymentId = '';
    }

    document.getElementById('spSupplier').addEventListener('change', () => {
      const select = document.getElementById('spSupplier');
      const balance = select.options[select.selectedIndex]?.dataset.balance || '0';
      document.getElementById('spAmount').max = Math.round(Number(balance));
    });

    document.getElementById('spSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('spMsg');
      const btn = document.getElementById('spSaveBtn');
      msg.textContent = '';
      msg.style.color = '';

      const supplierId = document.getElementById('spSupplier').value;
      const branchId = document.getElementById('spBranch').value;
      const amount = document.getElementById('spAmount').value;

      if (!supplierId || !branchId) {
        msg.textContent = 'يجب اختيار المورّد والفرع';
        msg.style.color = 'var(--danger)';
        return;
      }
      if (!amount || Number(amount) <= 0 || !Number.isInteger(Number(amount))) {
        msg.textContent = 'المبلغ يجب أن يكون رقمًا صحيحًا أكبر من صفر';
        msg.style.color = 'var(--danger)';
        return;
      }

      btn.disabled = true;
      try {
        await window.API.apiRequest(`/purchases/suppliers/${supplierId}/payments`, {
          method: 'POST',
          body: {
            branch_id: branchId,
            amount: Number(amount),
            payment_method: document.getElementById('spMethod').value,
            note: document.getElementById('spNote').value.trim() || null,
          },
        });
        msg.textContent = 'تم تسجيل الدفعة بنجاح';
        msg.style.color = 'var(--success)';
        setTimeout(() => pages.supplierPayments(), 900);
      } catch (err) {
        msg.textContent = err.message || 'تعذّر تسجيل الدفعة';
        msg.style.color = 'var(--danger)';
        btn.disabled = false;
      }
    });
  },

  async purchaseSettings() {
    content.innerHTML = pageHeader('إعدادات المشتريات', 'إعدادات عامة لسير عمل المشتريات - قيد الإضافة تدريجيًا', { page: 'purchasesHub', label: 'المشتريات' });
    content.insertAdjacentHTML('beforeend', noteBox('هذي الصفحة قيد البناء. لو عندك إعدادات محددة تحتاجها (مثلاً: مدة سداد افتراضية، حد موافقة على أوامر الشراء، مخزن افتراضي...)، أخبرني وأبنيها بخطوة قادمة.'));
  },

  async transfers() {
    content.innerHTML = pageHeader('التحويلات بين الفروع', 'دورة الحالة: معلّق ← موافَق ← مشحون (يخصم من المصدر) ← مستلم (يضيف للوجهة)');
    content.innerHTML += await renderTable({
      endpoint: '/transfers',
      params: branchParam(),
      emptyText: 'لا توجد تحويلات',
      enrich: async () => { await getBranchesMap(); },
      columns: [
        { label: 'الرقم', key: 'number' },
        { label: 'من فرع', render: (r) => esc((nameCache.branches || {})[r.from_branch_id] || r.from_branch_id) },
        { label: 'إلى فرع', render: (r) => esc((nameCache.branches || {})[r.to_branch_id] || r.to_branch_id) },
        { label: 'التاريخ', render: (r) => fmtDate(r.created_at) },
        { label: 'الحالة', render: (r) => badge(r.status) },
      ],
    });
  },

  async cashbox() {
    let branchesList = [];
    try {
      branchesList = await window.API.apiRequest('/branches');
    } catch (_) {
      branchesList = [];
    }

    let bodyHtml;
    if (!currentBranchId) {
      bodyHtml = noteBox('حركات الصندوق التفصيلية تتطلب اختيار فرع محدد أعلى الشاشة. أرصدة كل الصناديق معروضة أدناه.');
      bodyHtml += await renderTable({
        endpoint: '/cashbox/balance',
        params: {},
        emptyText: 'لا توجد صناديق',
        enrich: async () => { await getBranchesMap(); },
        columns: [
          { label: 'الفرع', render: (r) => esc((nameCache.branches || {})[r.branch_id] || r.branch_id) },
          { label: 'الرصيد', render: (r) => `<span class="num">${fmtMoney(r.balance)}</span>` },
        ],
      });
    } else {
      bodyHtml = await renderTable({
        endpoint: '/cashbox/transactions',
        params: { branch_id: currentBranchId },
        emptyText: 'لا توجد حركات صندوق',
        columns: [
          { label: 'التاريخ', render: (r) => fmtDate(r.created_at) },
          { label: 'النوع', render: (r) => (r.type === 'RECEIPT' ? 'قبض' : r.type === 'PAYMENT' ? 'صرف' : r.type) },
          { label: 'المبلغ', render: (r) => `<span class="num">${fmtMoney(r.amount)}</span>` },
          { label: 'الرصيد قبل', render: (r) => `<span class="num">${fmtMoney(r.balance_before)}</span>` },
          { label: 'الرصيد بعد', render: (r) => `<span class="num">${fmtMoney(r.balance_after)}</span>` },
          { label: 'ملاحظات', key: 'memo' },
        ],
      });
    }

    content.innerHTML = pageHeader('الصندوق', 'حركات القبض والصرف - بنفس نمط رصيد قبل/بعد المستخدم بالمخزون', { page: 'financeHub', label: 'المالية' });

    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;max-width:520px;margin-bottom:20px;">
        <h3 style="margin:0 0 16px;font-size:17px;">حركة صندوق يدوية (قبض / صرف)</h3>
        <div style="display:flex;flex-direction:column;gap:14px;">
          <div class="field">
            <label>الفرع</label>
            <select id="cbBranch">
              <option value="">— اختر الفرع —</option>
              ${branchesList.map((b) => `<option value="${esc(b.id)}" ${b.id === currentBranchId ? 'selected' : ''}>${esc(b.name)}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>نوع الحركة</label>
            <select id="cbType">
              <option value="RECEIPT">قبض (زيادة رصيد الصندوق)</option>
              <option value="PAYMENT">صرف (نقص من رصيد الصندوق)</option>
            </select>
          </div>
          <div class="field">
            <label>المبلغ (دينار)</label>
            <input type="number" id="cbAmount" min="1" step="1" />
          </div>
          <div class="field">
            <label>ملاحظات (اختياري)</label>
            <input type="text" id="cbMemo" placeholder="مثلاً: تحصيل ذمة عميل، مصروف كهرباء..." />
          </div>
          <div id="cbMsg" style="font-size:14.5px;"></div>
          <button type="button" class="btn btn-primary" id="cbSaveBtn">تنفيذ العملية</button>
        </div>
      </div>
    `);

    content.insertAdjacentHTML('beforeend', bodyHtml);

    document.getElementById('cbSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('cbMsg');
      const btn = document.getElementById('cbSaveBtn');
      msg.textContent = '';
      msg.style.color = '';

      const branchId = document.getElementById('cbBranch').value;
      const amount = document.getElementById('cbAmount').value;

      if (!branchId) {
        msg.textContent = 'يجب اختيار الفرع';
        msg.style.color = 'var(--danger)';
        return;
      }
      if (!amount || Number(amount) <= 0) {
        msg.textContent = 'المبلغ يجب أن يكون أكبر من صفر';
        msg.style.color = 'var(--danger)';
        return;
      }
      if (!Number.isInteger(Number(amount))) {
        msg.textContent = 'المبلغ يجب أن يكون رقمًا صحيحًا بدون كسور';
        msg.style.color = 'var(--danger)';
        return;
      }

      btn.disabled = true;
      try {
        await window.API.apiRequest('/cashbox/transactions', {
          method: 'POST',
          body: {
            branch_id: branchId,
            type: document.getElementById('cbType').value,
            amount: Number(amount),
            memo: document.getElementById('cbMemo').value.trim() || null,
          },
        });
        msg.textContent = 'تم تنفيذ العملية بنجاح';
        msg.style.color = 'var(--success)';
        setTimeout(() => pages.cashbox(), 900);
      } catch (err) {
        msg.textContent = err.message || 'تعذّر تنفيذ العملية';
        msg.style.color = 'var(--danger)';
        btn.disabled = false;
      }
    });
  },

  // سندات القبض وسندات الصرف يتشاركان نفس البنية بالضبط (فرق فقط بنوع الحركة) - دالة
  // مشتركة واحدة تبني الصفحتين بدل تكرار نفس الكود مرتين بشكل شبه مطابق
  async _cashVoucherPage(txType, title, sub) {
    let branchesList = [];
    let vouchersList = [];
    try { branchesList = await window.API.apiRequest('/branches'); } catch (_) { branchesList = []; }
    try { vouchersList = await window.API.apiRequest('/cashbox/transactions', { params: { type: txType, ...branchParam() } }); } catch (_) { vouchersList = []; }
    const branchesMap = await getBranchesMap();

    content.innerHTML = pageHeader(title, sub, { page: 'financeHub', label: 'المالية' });

    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;max-width:520px;margin-bottom:20px;">
        <h3 style="margin:0 0 16px;font-size:17px;">${esc(title)} جديد</h3>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px;">
          <div class="field">
            <label>الفرع</label>
            <select id="voucherBranch">
              <option value="">— اختر الفرع —</option>
              ${branchesList.map((b) => `<option value="${esc(b.id)}">${esc(b.name)}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>المبلغ (دينار)</label>
            <input type="number" id="voucherAmount" min="1" step="1" />
          </div>
        </div>
        <div class="field" style="margin-bottom:14px;">
          <label>البيان/الوصف</label>
          <input type="text" id="voucherMemo" placeholder="مثلاً: تحصيل نقدي من عميل خارج فاتورة" />
        </div>
        <div id="voucherMsg" style="font-size:14.5px;margin-bottom:10px;"></div>
        <button type="button" class="btn btn-primary" id="voucherSaveBtn">تسجيل ${esc(title)}</button>
      </div>
    `);

    content.insertAdjacentHTML('beforeend', `
      <div class="table-wrap"><table class="data-table">
        <thead><tr><th>التاريخ</th><th>الفرع</th><th>البيان</th><th>المبلغ</th><th></th></tr></thead>
        <tbody>${vouchersList.length ? vouchersList.map((v) => `
          <tr>
            <td>${fmtDate(v.created_at)}</td>
            <td>${esc(branchesMap[v.branch_id] || '—')}</td>
            <td>${esc(v.memo || '—')}</td>
            <td class="num" style="font-weight:600;">${fmtMoney(v.amount)}</td>
            <td><button class="btn btn-ghost" data-print-voucher="${esc(v.id)}" style="padding:4px 10px;font-size:13.5px;">معاينة/طباعة</button></td>
          </tr>
        `).join('') : `<tr><td colspan="5" class="loading-row">لا توجد سندات مسجّلة بعد</td></tr>`}</tbody>
      </table></div>
    `);

    document.querySelector('.table-wrap').addEventListener('click', async (e) => {
      const btn = e.target.closest('[data-print-voucher]');
      if (!btn) return;
      btn.disabled = true;
      try {
        await downloadBlobFile(`/cashbox/transactions/${btn.dataset.printVoucher}/pdf`, `voucher-${btn.dataset.printVoucher.slice(0, 8)}.pdf`);
      } catch (err) {
        alert(err.message || 'تعذّر توليد ملف PDF');
      } finally {
        btn.disabled = false;
      }
    });

    document.getElementById('voucherSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('voucherMsg');
      const btn = document.getElementById('voucherSaveBtn');
      msg.textContent = '';
      msg.style.color = '';

      const branchId = document.getElementById('voucherBranch').value;
      const amount = document.getElementById('voucherAmount').value;

      if (!branchId) {
        msg.textContent = 'يجب اختيار الفرع';
        msg.style.color = 'var(--danger)';
        return;
      }
      if (!amount || Number(amount) <= 0 || !Number.isInteger(Number(amount))) {
        msg.textContent = 'المبلغ يجب أن يكون رقمًا صحيحًا أكبر من صفر';
        msg.style.color = 'var(--danger)';
        return;
      }

      btn.disabled = true;
      try {
        await window.API.apiRequest('/cashbox/transactions', {
          method: 'POST',
          body: {
            branch_id: branchId,
            type: txType,
            amount: Number(amount),
            memo: document.getElementById('voucherMemo').value.trim() || null,
          },
        });
        msg.textContent = 'تم التسجيل بنجاح';
        msg.style.color = 'var(--success)';
        setTimeout(() => pages[txType === 'RECEIPT' ? 'receiptVouchers' : 'paymentVouchers'](), 700);
      } catch (err) {
        msg.textContent = err.message || 'تعذّر التسجيل';
        msg.style.color = 'var(--danger)';
        btn.disabled = false;
      }
    });
  },

  async receiptVouchers() {
    return pages._cashVoucherPage('RECEIPT', 'سند قبض', 'قبض نقدي يدوي غير مرتبط بفاتورة (مثلاً تحصيل ذمم خارج النظام) - يزيد رصيد صندوق الفرع فورًا');
  },

  async paymentVouchers() {
    return pages._cashVoucherPage('PAYMENT', 'سند صرف', 'صرف نقدي يدوي عام غير مرتبط بفئة مصروف محدَّدة (للمصروفات المصنَّفة استخدم صفحة "المصروفات") - ينقص رصيد صندوق الفرع فورًا');
  },

  async bankAccounts() {
    let branchesList = [];
    let accountsList = [];
    try { branchesList = await window.API.apiRequest('/branches'); } catch (_) { branchesList = []; }
    try { accountsList = await window.API.apiRequest('/cashbox/bank-accounts', { params: branchParam() }); } catch (_) { accountsList = []; }
    const branchesMap = await getBranchesMap();

    content.innerHTML = pageHeader('الخزائن والحسابات البنكية', 'كل حساب مرتبط بحساب فعلي مستقل بدليل الحسابات، برصيد حقيقي مُرحَّل محاسبيًا - يدعم تقارير مالية منفصلة لكل حساب', { page: 'financeHub', label: 'المالية' });

    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;max-width:520px;margin-bottom:20px;">
        <h3 style="margin:0 0 16px;font-size:17px;">إضافة خزينة أو حساب بنكي</h3>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px;">
          <div class="field">
            <label>الاسم</label>
            <input type="text" id="bankAccName" placeholder="مثلاً: الخزينة الرئيسية - بغداد" />
          </div>
          <div class="field">
            <label>النوع</label>
            <select id="bankAccType">
              <option value="SAFE">خزينة</option>
              <option value="BANK">حساب بنكي</option>
            </select>
          </div>
          <div class="field" id="bankNameField" style="display:none;">
            <label>اسم البنك</label>
            <input type="text" id="bankAccBankName" />
          </div>
          <div class="field" id="bankNumberField" style="display:none;">
            <label>رقم الحساب</label>
            <input type="text" id="bankAccNumber" />
          </div>
          <div class="field">
            <label>الفرع (اختياري)</label>
            <select id="bankAccBranch">
              <option value="">— عام (غير مرتبط بفرع) —</option>
              ${branchesList.map((b) => `<option value="${esc(b.id)}">${esc(b.name)}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>ملاحظات (اختياري)</label>
            <input type="text" id="bankAccNotes" />
          </div>
        </div>
        <div id="bankAccMsg" style="font-size:14.5px;margin-bottom:10px;"></div>
        <button type="button" class="btn btn-primary" id="bankAccSaveBtn">إضافة</button>
      </div>
    `);

    content.insertAdjacentHTML('beforeend', `
      <div class="table-wrap"><table class="data-table">
        <thead><tr><th>الاسم</th><th>النوع</th><th>البنك</th><th>رقم الحساب</th><th>الفرع</th><th>الرصيد</th><th></th></tr></thead>
        <tbody>${accountsList.length ? accountsList.map((a) => `
          <tr>
            <td>${esc(a.name)}</td>
            <td>${a.account_type === 'BANK' ? 'حساب بنكي' : 'خزينة'}</td>
            <td>${esc(a.bank_name || '—')}</td>
            <td>${esc(a.account_number || '—')}</td>
            <td>${esc(branchesMap[a.branch_id] || 'عام')}</td>
            <td class="num" style="font-weight:700;">${fmtMoney(a.balance)}</td>
            <td><button class="btn btn-primary" data-bank-account-tx="${esc(a.id)}" data-bank-account-name="${esc(a.name)}" style="padding:4px 10px;font-size:13.5px;">تسجيل حركة</button></td>
          </tr>
        `).join('') : `<tr><td colspan="7" class="loading-row">لا توجد خزائن أو حسابات بنكية مضافة بعد</td></tr>`}</tbody>
      </table></div>
    `);

    document.querySelector('.table-wrap').addEventListener('click', (e) => {
      const btn = e.target.closest('[data-bank-account-tx]');
      if (!btn) return;
      const accId = btn.dataset.bankAccountTx;
      const accName = btn.dataset.bankAccountName;
      showDetailModal(`تسجيل حركة - ${esc(accName)}`, `
        <div style="display:flex;flex-direction:column;gap:14px;">
          <div class="field">
            <label>النوع</label>
            <select id="baTxType">
              <option value="RECEIPT">قبض (إيداع)</option>
              <option value="PAYMENT">صرف (سحب)</option>
            </select>
          </div>
          <div class="field">
            <label>المبلغ (دينار)</label>
            <input type="number" id="baTxAmount" min="1" step="1" />
          </div>
          <div class="field">
            <label>البيان</label>
            <input type="text" id="baTxMemo" placeholder="مثلاً: إيداع نقدي من صندوق الفرع" />
          </div>
          <div id="baTxMsg" style="font-size:14.5px;"></div>
          <button type="button" class="btn btn-primary" id="baTxSaveBtn">تسجيل</button>
        </div>
      `);
      document.getElementById('baTxSaveBtn').addEventListener('click', async () => {
        const msg = document.getElementById('baTxMsg');
        const saveBtn = document.getElementById('baTxSaveBtn');
        msg.textContent = '';
        const amount = document.getElementById('baTxAmount').value;
        if (!amount || Number(amount) <= 0 || !Number.isInteger(Number(amount))) {
          msg.textContent = 'المبلغ يجب أن يكون رقمًا صحيحًا أكبر من صفر';
          msg.style.color = 'var(--danger)';
          return;
        }
        saveBtn.disabled = true;
        try {
          await window.API.apiRequest(`/cashbox/bank-accounts/${accId}/transactions`, {
            method: 'POST',
            body: {
              type: document.getElementById('baTxType').value,
              amount: Number(amount),
              memo: document.getElementById('baTxMemo').value.trim() || null,
            },
          });
          msg.textContent = 'تم التسجيل بنجاح';
          msg.style.color = 'var(--success)';
          setTimeout(() => {
            document.getElementById('detailModalOverlay')?.remove();
            pages.bankAccounts();
          }, 700);
        } catch (err) {
          msg.textContent = err.message || 'تعذّر التسجيل';
          msg.style.color = 'var(--danger)';
          saveBtn.disabled = false;
        }
      });
    });

    document.getElementById('bankAccType').addEventListener('change', (e) => {
      const isBank = e.target.value === 'BANK';
      document.getElementById('bankNameField').style.display = isBank ? 'flex' : 'none';
      document.getElementById('bankNumberField').style.display = isBank ? 'flex' : 'none';
    });

    document.getElementById('bankAccSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('bankAccMsg');
      const btn = document.getElementById('bankAccSaveBtn');
      msg.textContent = '';
      msg.style.color = '';

      const name = document.getElementById('bankAccName').value.trim();
      if (!name) {
        msg.textContent = 'الاسم مطلوب';
        msg.style.color = 'var(--danger)';
        return;
      }

      btn.disabled = true;
      try {
        await window.API.apiRequest('/cashbox/bank-accounts', {
          method: 'POST',
          body: {
            name,
            account_type: document.getElementById('bankAccType').value,
            bank_name: document.getElementById('bankAccBankName').value.trim() || null,
            account_number: document.getElementById('bankAccNumber').value.trim() || null,
            branch_id: document.getElementById('bankAccBranch').value || null,
            notes: document.getElementById('bankAccNotes').value.trim() || null,
          },
        });
        msg.textContent = 'تمت الإضافة بنجاح';
        msg.style.color = 'var(--success)';
        setTimeout(() => pages.bankAccounts(), 700);
      } catch (err) {
        msg.textContent = err.message || 'تعذّرت الإضافة';
        msg.style.color = 'var(--danger)';
        btn.disabled = false;
      }
    });
  },

  async debtorCreditorAccounts() {
    let customersList = [];
    let suppliersList = [];
    try { customersList = await window.API.apiRequest('/customers'); } catch (_) { customersList = []; }
    try { suppliersList = await window.API.apiRequest('/purchases/suppliers'); } catch (_) { suppliersList = []; }
    const debtors = customersList.filter((c) => Number(c.balance) > 0).sort((a, b) => Number(b.balance) - Number(a.balance));
    const creditors = suppliersList.filter((s) => Number(s.balance) > 0).sort((a, b) => Number(b.balance) - Number(a.balance));
    const totalDebtors = debtors.reduce((acc, c) => acc + Number(c.balance), 0);
    const totalCreditors = creditors.reduce((acc, s) => acc + Number(s.balance), 0);

    content.innerHTML = pageHeader('الحسابات المدينة والدائنة', 'ملخص موحّد: العملاء المدينون لنا (نستحق منهم) والموردون الدائنون لنا (نستحق لهم)', { page: 'financeHub', label: 'المالية' });

    content.insertAdjacentHTML('beforeend', `
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:20px;">
        <div>
          <div class="card" style="padding:16px 20px;margin-bottom:14px;">
            <div style="font-size:14.5px;color:var(--text-muted);margin-bottom:6px;">إجمالي الحسابات المدينة (عملاء)</div>
            <div class="num" style="font-size:22.5px;font-weight:800;color:var(--danger);">${fmtMoney(totalDebtors)} د.ع</div>
          </div>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>العميل</th><th>المبلغ</th></tr></thead>
            <tbody>${debtors.length ? debtors.map((c) => `<tr><td>${esc(c.name)}</td><td class="num" style="color:var(--danger);font-weight:600;">${fmtMoney(c.balance)}</td></tr>`).join('') : `<tr><td colspan="2" class="loading-row">لا يوجد عملاء مدينون حاليًا</td></tr>`}</tbody>
          </table></div>
        </div>
        <div>
          <div class="card" style="padding:16px 20px;margin-bottom:14px;">
            <div style="font-size:14.5px;color:var(--text-muted);margin-bottom:6px;">إجمالي الحسابات الدائنة (موردون)</div>
            <div class="num" style="font-size:22.5px;font-weight:800;color:var(--warning);">${fmtMoney(totalCreditors)} د.ع</div>
          </div>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>المورّد</th><th>المبلغ</th></tr></thead>
            <tbody>${creditors.length ? creditors.map((s) => `<tr><td>${esc(s.name)}</td><td class="num" style="color:var(--warning);font-weight:600;">${fmtMoney(s.balance)}</td></tr>`).join('') : `<tr><td colspan="2" class="loading-row">لا يوجد موردون دائنون حاليًا</td></tr>`}</tbody>
          </table></div>
        </div>
      </div>
    `);
  },

  async financeSettings() {
    content.innerHTML = pageHeader('إعدادات المالية', 'إعدادات عامة لسير عمل المالية - قيد الإضافة تدريجيًا', { page: 'financeHub', label: 'المالية' });
    content.insertAdjacentHTML('beforeend', noteBox('هذي الصفحة قيد البناء. لو عندك إعدادات محددة تحتاجها، أخبرني وأبنيها بخطوة قادمة.'));
  },

  async accountingPeriods() {
    let periods = [];
    try { periods = await window.API.apiRequest('/accounting/periods'); } catch (_) { periods = []; }

    content.innerHTML = pageHeader('الفترات المحاسبية', 'إغلاق فترة (شهر) يمنع أي قيد يدوي جديد بتاريخ ضمنها - القيود التلقائية (فواتير/مصروفات/رواتب) غير متأثرة، تبقى بتاريخ اليوم دائمًا', { page: 'financeHub', label: 'المالية' });

    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;max-width:420px;margin-bottom:20px;">
        <h3 style="margin:0 0 16px;font-size:15px;">إغلاق / إعادة فتح فترة</h3>
        <div class="field" style="margin-bottom:14px;">
          <label>الشهر</label>
          <input type="month" id="periodMonthInput" value="${new Date().toISOString().slice(0, 7)}" />
        </div>
        <div id="periodActionMsg" style="font-size:13px;margin-bottom:10px;"></div>
        <div style="display:flex;gap:8px;">
          <button type="button" class="btn btn-primary" id="closePeriodBtn">إغلاق الفترة</button>
          <button type="button" class="btn btn-ghost" id="reopenPeriodBtn">إعادة فتح (صلاحية عليا فقط)</button>
        </div>
      </div>
      <div class="table-wrap"><table class="data-table">
        <thead><tr><th>الشهر</th><th>الحالة</th><th>تاريخ الإغلاق</th></tr></thead>
        <tbody>${periods.length ? periods.map((p) => `
          <tr>
            <td>${esc(p.period_label)}</td>
            <td>${p.status === 'CLOSED' ? '<span style="color:var(--danger);font-weight:700;">مُغلَقة 🔒</span>' : '<span style="color:var(--success);">مفتوحة</span>'}</td>
            <td>${p.closed_at ? fmtDate(p.closed_at) : '—'}</td>
          </tr>
        `).join('') : `<tr><td colspan="3" class="loading-row">لا توجد فترات مُغلَقة أو معاد فتحها صراحة - كل الأشهر مفتوحة افتراضيًا</td></tr>`}</tbody>
      </table></div>
    `);

    document.getElementById('closePeriodBtn').addEventListener('click', async () => {
      const msg = document.getElementById('periodActionMsg');
      const monthVal = document.getElementById('periodMonthInput').value;
      if (!monthVal) { msg.textContent = 'اختر الشهر أولاً'; msg.style.color = 'var(--danger)'; return; }
      try {
        await window.API.apiRequest('/accounting/periods/close', { method: 'POST', body: { period_label: monthVal } });
        msg.textContent = 'تم إغلاق الفترة بنجاح'; msg.style.color = 'var(--success)';
        setTimeout(() => pages.accountingPeriods(), 700);
      } catch (err) { msg.textContent = err.message || 'تعذّر الإغلاق'; msg.style.color = 'var(--danger)'; }
    });

    document.getElementById('reopenPeriodBtn').addEventListener('click', async () => {
      const msg = document.getElementById('periodActionMsg');
      const monthVal = document.getElementById('periodMonthInput').value;
      if (!monthVal) { msg.textContent = 'اختر الشهر أولاً'; msg.style.color = 'var(--danger)'; return; }
      try {
        await window.API.apiRequest('/accounting/periods/reopen', { method: 'POST', body: { period_label: monthVal } });
        msg.textContent = 'تم إعادة فتح الفترة بنجاح'; msg.style.color = 'var(--success)';
        setTimeout(() => pages.accountingPeriods(), 700);
      } catch (err) { msg.textContent = err.message || 'تعذّرت إعادة الفتح (صلاحية عليا فقط)'; msg.style.color = 'var(--danger)'; }
    });
  },

  async hrHub() {
    const tiles = [
      { page: 'employees', label: 'الموظفون', color: '#7C3AED', icon: 'users' },
      { page: 'attendance', label: 'الحضور والانصراف', color: '#0891B2', icon: 'clock' },
      { page: 'leaves', label: 'الإجازات', color: '#16A34A', icon: 'doc' },
      { page: 'loans', label: 'السلف والقروض', color: '#EA580C', icon: 'wallet' },
      { page: 'bonuses', label: 'المكافآت والحوافز', color: '#CA8A04', icon: 'gear' },
      { page: 'penalties', label: 'العقوبات والخصومات', color: '#DC2626', icon: 'alert' },
      { page: 'allowances', label: 'البدلات والمخصصات', color: '#4F46E5', icon: 'receipt' },
      { page: 'overtime', label: 'العمل الإضافي', color: '#0F9B8E', icon: 'clock' },
      { page: 'payrollRuns', label: 'مسير الرواتب', color: '#2563EB', icon: 'notebook' },
      { page: 'hrSettings', label: 'إعدادات الرواتب', color: '#475569', icon: 'gear' },
    ];
    const tilesHtml = tiles.map((t) => `
      <button type="button" class="home-tile" data-page="${t.page}">
        <span class="home-tile-icon" style="${tileIconStyle(t.color, t.icon)}"></span>
        <span class="home-tile-label">${esc(t.label)}</span>
      </button>
    `).join('');
    content.innerHTML = `<div class="home-launcher"><div class="home-tiles-grid">${tilesHtml}</div></div>`;
    document.querySelectorAll('.home-tile').forEach((tile) => {
      tile.addEventListener('click', () => window.Router.navigateTo(tile.dataset.page));
    });
  },

  async employees() {
    let branchesList = [];
    let employeesList = [];
    try { branchesList = await window.API.apiRequest('/branches'); } catch (_) { branchesList = []; }
    try { employeesList = await window.API.apiRequest('/hr/employees', { params: branchParam() }); } catch (_) { employeesList = []; }
    const branchesMap = await getBranchesMap();

    content.innerHTML = pageHeader('الموظفون', 'ملف كل موظف يحوي بياناته، راتبه، حضوره، إجازاته، سلفه، ومكافآته بصفحة واحدة', { page: 'hrHub', label: 'الموظفون والرواتب' });

    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;margin-bottom:20px;">
        <h3 style="margin:0 0 16px;font-size:15px;">موظف جديد</h3>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px;">
          <div class="field"><label>الاسم الكامل</label><input type="text" id="empName" /></div>
          <div class="field"><label>الفرع</label><select id="empBranch"><option value="">— اختر —</option>${branchesList.map((b) => `<option value="${esc(b.id)}">${esc(b.name)}</option>`).join('')}</select></div>
          <div class="field"><label>القسم (اختياري)</label><input type="text" id="empDept" /></div>
          <div class="field"><label>الوظيفة (اختياري)</label><input type="text" id="empPosition" /></div>
          <div class="field"><label>رقم الهاتف (اختياري)</label><input type="text" id="empPhone" /></div>
          <div class="field"><label>نوع الموظف</label>
            <select id="empType">
              <option value="FULL_TIME">دوام كامل</option>
              <option value="PART_TIME">دوام جزئي</option>
              <option value="CONTRACT">عقد</option>
              <option value="DAILY_WAGE">أجور يومية</option>
            </select>
          </div>
          <div class="field"><label>الراتب الأساسي (دينار)</label><input type="number" id="empSalary" min="0" step="1" value="0" /></div>
          <div class="field"><label>تاريخ التعيين (اختياري)</label><input type="date" id="empHireDate" /></div>
        </div>
        <div id="empMsg" style="font-size:13px;margin-bottom:10px;"></div>
        <button type="button" class="btn btn-primary" id="empSaveBtn">إضافة الموظف</button>
      </div>
    `);

    content.insertAdjacentHTML('beforeend', `
      <div class="table-wrap"><table class="data-table">
        <thead><tr><th>الرقم الوظيفي</th><th>الاسم</th><th>القسم</th><th>الوظيفة</th><th>الفرع</th><th>الراتب الأساسي</th><th>الحالة</th><th></th></tr></thead>
        <tbody>${employeesList.length ? employeesList.map((e) => `
          <tr>
            <td>${esc(e.employee_number)}</td>
            <td>${esc(e.full_name)}</td>
            <td>${esc(e.department || '—')}</td>
            <td>${esc(e.position || '—')}</td>
            <td>${esc(branchesMap[e.branch_id] || '—')}</td>
            <td class="num">${fmtMoney(e.basic_salary)}</td>
            <td>${badge(e.status)}</td>
            <td><button class="btn btn-primary" data-open-employee="${esc(e.id)}" style="padding:4px 10px;font-size:12px;">فتح الملف</button></td>
          </tr>
        `).join('') : `<tr><td colspan="8" class="loading-row">لا يوجد موظفون مضافون بعد</td></tr>`}</tbody>
      </table></div>
    `);

    document.querySelector('.table-wrap').addEventListener('click', (e) => {
      const btn = e.target.closest('[data-open-employee]');
      if (!btn) return;
      pendingEmployeeId = btn.dataset.openEmployee;
      window.Router.navigateTo('employeeProfile');
    });

    document.getElementById('empSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('empMsg');
      const btn = document.getElementById('empSaveBtn');
      msg.textContent = '';
      const name = document.getElementById('empName').value.trim();
      const branchId = document.getElementById('empBranch').value;
      if (!name || !branchId) {
        msg.textContent = 'الاسم والفرع مطلوبان';
        msg.style.color = 'var(--danger)';
        return;
      }
      const salary = document.getElementById('empSalary').value;
      if (salary !== '' && (!Number.isInteger(Number(salary)) || Number(salary) < 0)) {
        msg.textContent = 'الراتب الأساسي يجب أن يكون رقمًا صحيحًا';
        msg.style.color = 'var(--danger)';
        return;
      }
      btn.disabled = true;
      try {
        await window.API.apiRequest('/hr/employees', {
          method: 'POST',
          body: {
            employee_number: '',
            full_name: name,
            branch_id: branchId,
            department: document.getElementById('empDept').value.trim() || null,
            position: document.getElementById('empPosition').value.trim() || null,
            phone: document.getElementById('empPhone').value.trim() || null,
            employment_type: document.getElementById('empType').value,
            basic_salary: Number(salary) || 0,
            hire_date: document.getElementById('empHireDate').value ? new Date(document.getElementById('empHireDate').value).toISOString() : null,
          },
        });
        msg.textContent = 'تمت إضافة الموظف بنجاح';
        msg.style.color = 'var(--success)';
        setTimeout(() => pages.employees(), 700);
      } catch (err) {
        msg.textContent = err.message || 'تعذّرت الإضافة';
        msg.style.color = 'var(--danger)';
        btn.disabled = false;
      }
    });
  },

  async employeeProfile() {
    if (!pendingEmployeeId) {
      content.innerHTML = pageHeader('ملف الموظف', '...', { page: 'employees', label: 'الموظفون' });
      content.insertAdjacentHTML('beforeend', noteBox('افتح ملف موظف من صفحة "الموظفون" - اضغط "فتح الملف".'));
      return;
    }
    const employeeId = pendingEmployeeId;
    pendingEmployeeId = '';

    let emp;
    try { emp = await window.API.apiRequest(`/hr/employees/${employeeId}`); } catch (_) {
      content.innerHTML = pageHeader('ملف الموظف', '...', { page: 'employees', label: 'الموظفون' });
      content.insertAdjacentHTML('beforeend', noteBox('تعذّر جلب بيانات هذا الموظف.'));
      return;
    }
    const branchesMap = await getBranchesMap();

    content.innerHTML = pageHeader(`ملف الموظف — ${emp.full_name}`, `${esc(emp.employee_number)} | ${esc(emp.position || '—')} | ${esc(branchesMap[emp.branch_id] || '—')}`, { page: 'employees', label: 'الموظفون' });

    content.insertAdjacentHTML('beforeend', `
      <div style="display:flex;gap:8px;margin-bottom:16px;flex-wrap:wrap;">
        <button type="button" class="btn btn-primary" data-emp-tab="summary">الملخص</button>
        <button type="button" class="btn btn-ghost" data-emp-tab="salary">الراتب والمزايا</button>
        <button type="button" class="btn btn-ghost" data-emp-tab="attendance">الحضور والانصراف</button>
        <button type="button" class="btn btn-ghost" data-emp-tab="leaves">الإجازات</button>
        <button type="button" class="btn btn-ghost" data-emp-tab="loans">السلف والقروض</button>
        <button type="button" class="btn btn-ghost" data-emp-tab="history">سجل التغييرات</button>
      </div>
      <div id="empProfileContent"></div>
    `);

    async function renderTab(tab) {
      document.querySelectorAll('[data-emp-tab]').forEach((b) => { b.className = b.dataset.empTab === tab ? 'btn btn-primary' : 'btn btn-ghost'; });
      const area = document.getElementById('empProfileContent');
      area.innerHTML = `<div class="loading-row" style="color:var(--text-muted);font-size:14.5px;">جارٍ التحميل...</div>`;

      if (tab === 'summary') {
        let loans = [], leaveBalance = [], recentPayroll = [];
        try { loans = await window.API.apiRequest('/hr/loans', { params: { employee_id: employeeId } }); } catch (_) {}
        try { leaveBalance = await window.API.apiRequest(`/hr/leave-balance/${employeeId}`); } catch (_) {}
        try { recentPayroll = await window.API.apiRequest('/hr/payroll-runs'); } catch (_) {}
        const myLines = recentPayroll.flatMap((r) => (r.lines || []).filter((l) => l.employee_id === employeeId).map((l) => ({ ...l, month: r.month, status: r.status })));
        const activeLoan = loans.find((l) => l.status === 'ACTIVE');
        area.innerHTML = `
          <div style="display:grid;grid-template-columns:repeat(auto-fit, minmax(160px, 1fr));gap:12px;margin-bottom:16px;">
            <div class="card" style="padding:14px 16px;"><div style="font-size:12px;color:var(--text-muted);">الراتب الأساسي</div><div class="num" style="font-size:17px;font-weight:800;">${fmtMoney(emp.basic_salary)}</div></div>
            <div class="card" style="padding:14px 16px;"><div style="font-size:12px;color:var(--text-muted);">إجازة سنوية متبقية</div><div class="num" style="font-size:17px;font-weight:800;">${(leaveBalance.find((b) => b.leave_type_name === 'إجازة سنوية') || {}).remaining ?? '—'} يوم</div></div>
            <div class="card" style="padding:14px 16px;"><div style="font-size:12px;color:var(--text-muted);">سلفة نشطة</div><div class="num" style="font-size:17px;font-weight:800;">${activeLoan ? fmtMoney(activeLoan.remaining_balance) : '—'}</div></div>
            <div class="card" style="padding:14px 16px;"><div style="font-size:12px;color:var(--text-muted);">آخر مسير راتب</div><div class="num" style="font-size:17px;font-weight:800;">${myLines.length ? fmtMoney(myLines[myLines.length - 1].net_salary) : '—'}</div></div>
          </div>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>الشهر</th><th>الأساسي</th><th>البدلات</th><th>الإضافي</th><th>المكافآت</th><th>الخصومات</th><th>الصافي</th><th>الحالة</th></tr></thead>
            <tbody>${myLines.length ? myLines.map((l) => `<tr><td>${esc(l.month)}</td><td class="num">${fmtMoney(l.basic_salary)}</td><td class="num">${fmtMoney(l.total_allowances)}</td><td class="num">${fmtMoney(l.total_overtime)}</td><td class="num">${fmtMoney(l.total_bonuses)}</td><td class="num">${fmtMoney(l.total_deductions)}</td><td class="num" style="font-weight:700;">${fmtMoney(l.net_salary)}</td><td>${badge(l.status)}</td></tr>`).join('') : `<tr><td colspan="8" class="loading-row">لا توجد مسيرات رواتب سابقة</td></tr>`}</tbody>
          </table></div>
        `;
      } else if (tab === 'salary') {
        let allowances = [];
        try { allowances = await window.API.apiRequest('/hr/allowances', { params: { employee_id: employeeId } }); } catch (_) {}
        area.innerHTML = `
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>النوع</th><th>المبلغ الشهري</th><th>الحالة</th></tr></thead>
            <tbody>${allowances.length ? allowances.map((a) => `<tr><td>${esc(a.type)}</td><td class="num">${fmtMoney(a.amount)}</td><td>${a.is_active ? 'فعّال' : 'موقوف'}</td></tr>`).join('') : `<tr><td colspan="3" class="loading-row">لا توجد بدلات مسجَّلة - أضِفها من صفحة "البدلات والمخصصات"</td></tr>`}</tbody>
          </table></div>
        `;
      } else if (tab === 'attendance') {
        let records = [];
        try { records = await window.API.apiRequest('/hr/attendance', { params: { employee_id: employeeId } }); } catch (_) {}
        area.innerHTML = `
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>التاريخ</th><th>الدخول</th><th>الخروج</th><th>الحالة</th><th>دقائق التأخير</th></tr></thead>
            <tbody>${records.length ? records.map((r) => `<tr><td>${fmtDate(r.date)}</td><td>${r.check_in ? fmtDate(r.check_in) : '—'}</td><td>${r.check_out ? fmtDate(r.check_out) : '—'}</td><td>${badge(r.status)}</td><td class="num">${r.late_minutes || 0}</td></tr>`).join('') : `<tr><td colspan="5" class="loading-row">لا توجد سجلات حضور</td></tr>`}</tbody>
          </table></div>
        `;
      } else if (tab === 'leaves') {
        let requests = [], balance = [];
        try { requests = await window.API.apiRequest('/hr/leave-requests', { params: { employee_id: employeeId } }); } catch (_) {}
        try { balance = await window.API.apiRequest(`/hr/leave-balance/${employeeId}`); } catch (_) {}
        area.innerHTML = `
          <div style="display:grid;grid-template-columns:repeat(auto-fit, minmax(150px, 1fr));gap:10px;margin-bottom:16px;">
            ${balance.map((b) => `<div class="card" style="padding:12px 14px;"><div style="font-size:12px;color:var(--text-muted);">${esc(b.leave_type_name)}</div><div class="num" style="font-weight:700;">${b.remaining} من ${b.allocated} يوم</div></div>`).join('')}
          </div>
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>من</th><th>إلى</th><th>الأيام</th><th>السبب</th><th>الحالة</th></tr></thead>
            <tbody>${requests.length ? requests.map((r) => `<tr><td>${fmtDate(r.start_date)}</td><td>${fmtDate(r.end_date)}</td><td class="num">${r.days_count}</td><td>${esc(r.reason || '—')}</td><td>${badge(r.status)}</td></tr>`).join('') : `<tr><td colspan="5" class="loading-row">لا توجد طلبات إجازة</td></tr>`}</tbody>
          </table></div>
        `;
      } else if (tab === 'loans') {
        let loans = [];
        try { loans = await window.API.apiRequest('/hr/loans', { params: { employee_id: employeeId } }); } catch (_) {}
        area.innerHTML = `
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>المبلغ</th><th>تاريخ الصرف</th><th>عدد الأقساط</th><th>القسط الشهري</th><th>المتبقي</th><th>الحالة</th></tr></thead>
            <tbody>${loans.length ? loans.map((l) => `<tr><td class="num">${fmtMoney(l.amount)}</td><td>${fmtDate(l.issue_date)}</td><td class="num">${l.installments_count}</td><td class="num">${fmtMoney(l.installment_amount)}</td><td class="num" style="font-weight:700;">${fmtMoney(l.remaining_balance)}</td><td>${badge(l.status)}</td></tr>`).join('') : `<tr><td colspan="6" class="loading-row">لا توجد سلف مسجَّلة</td></tr>`}</tbody>
          </table></div>
        `;
      } else if (tab === 'history') {
        let history = [];
        try { history = await window.API.apiRequest(`/hr/employees/${employeeId}/salary-history`); } catch (_) {}
        area.innerHTML = `
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>التاريخ</th><th>الراتب السابق</th><th>الزيادة</th><th>الراتب الجديد</th><th>السبب</th></tr></thead>
            <tbody>${history.length ? history.map((h) => `<tr><td>${fmtDate(h.change_date)}</td><td class="num">${fmtMoney(h.previous_salary)}</td><td class="num" style="color:var(--success);">${fmtMoney(Number(h.new_salary) - Number(h.previous_salary))}</td><td class="num" style="font-weight:700;">${fmtMoney(h.new_salary)}</td><td>${esc(h.reason || '—')}</td></tr>`).join('') : `<tr><td colspan="5" class="loading-row">لا يوجد سجل</td></tr>`}</tbody>
          </table></div>
          <div class="card" style="padding:20px;margin-top:16px;max-width:420px;">
            <h3 style="margin:0 0 14px;font-size:15px;">تعديل الراتب</h3>
            <div class="field" style="margin-bottom:12px;"><label>الراتب الجديد (دينار)</label><input type="number" id="newSalaryInput" min="0" step="1" value="${emp.basic_salary}" /></div>
            <div class="field" style="margin-bottom:12px;"><label>السبب (اختياري)</label><input type="text" id="salaryChangeReason" placeholder="زيادة سنوية، ترقية..." /></div>
            <div id="salaryChangeMsg" style="font-size:13px;margin-bottom:10px;"></div>
            <button type="button" class="btn btn-primary" id="salaryChangeBtn">حفظ التعديل</button>
          </div>
        `;
        document.getElementById('salaryChangeBtn').addEventListener('click', async () => {
          const msg = document.getElementById('salaryChangeMsg');
          const newSalary = document.getElementById('newSalaryInput').value;
          if (!newSalary || !Number.isInteger(Number(newSalary)) || Number(newSalary) < 0) {
            msg.textContent = 'الراتب يجب أن يكون رقمًا صحيحًا';
            msg.style.color = 'var(--danger)';
            return;
          }
          try {
            await window.API.apiRequest(`/hr/employees/${employeeId}/salary-change`, {
              method: 'POST',
              body: { new_salary: Number(newSalary), reason: document.getElementById('salaryChangeReason').value.trim() || null },
            });
            msg.textContent = 'تم تعديل الراتب بنجاح';
            msg.style.color = 'var(--success)';
            setTimeout(() => renderTab('history'), 700);
          } catch (err) {
            msg.textContent = err.message || 'تعذّر التعديل';
            msg.style.color = 'var(--danger)';
          }
        });
      }
    }

    document.querySelectorAll('[data-emp-tab]').forEach((btn) => {
      btn.addEventListener('click', () => renderTab(btn.dataset.empTab));
    });
    renderTab('summary');
  },

  async attendance() {
    let employeesList = [];
    let records = [];
    try { employeesList = await window.API.apiRequest('/hr/employees', { params: branchParam() }); } catch (_) {}
    try { records = await window.API.apiRequest('/hr/attendance'); } catch (_) {}
    const empNameById = Object.fromEntries(employeesList.map((e) => [e.id, e.full_name]));

    content.innerHTML = pageHeader('الحضور والانصراف', 'تسجيل حضور/غياب/تأخير يوميًا لكل موظف', { page: 'hrHub', label: 'الموظفون والرواتب' });
    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;margin-bottom:20px;">
        <h3 style="margin:0 0 16px;font-size:15px;">تسجيل حضور</h3>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px;">
          <div class="field"><label>الموظف</label><select id="attEmployee">${employeesList.map((e) => `<option value="${esc(e.id)}">${esc(e.full_name)}</option>`).join('')}</select></div>
          <div class="field"><label>التاريخ</label><input type="date" id="attDate" value="${new Date().toISOString().slice(0, 10)}" /></div>
          <div class="field"><label>الحالة</label>
            <select id="attStatus">
              <option value="PRESENT">حاضر</option>
              <option value="ABSENT">غائب</option>
              <option value="LATE">متأخر</option>
              <option value="EARLY_LEAVE">خروج مبكر</option>
            </select>
          </div>
          <div class="field"><label>دقائق التأخير (اختياري)</label><input type="number" id="attLateMin" min="0" step="1" value="0" /></div>
        </div>
        <div id="attMsg" style="font-size:13px;margin-bottom:10px;"></div>
        <button type="button" class="btn btn-primary" id="attSaveBtn">تسجيل</button>
      </div>
      <div class="table-wrap"><table class="data-table">
        <thead><tr><th>الموظف</th><th>التاريخ</th><th>الحالة</th><th>دقائق التأخير</th></tr></thead>
        <tbody>${records.length ? records.map((r) => `<tr><td>${esc(empNameById[r.employee_id] || '—')}</td><td>${fmtDate(r.date)}</td><td>${badge(r.status)}</td><td class="num">${r.late_minutes || 0}</td></tr>`).join('') : `<tr><td colspan="4" class="loading-row">لا توجد سجلات</td></tr>`}</tbody>
      </table></div>
    `);
    document.getElementById('attSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('attMsg');
      const btn = document.getElementById('attSaveBtn');
      const employeeId = document.getElementById('attEmployee').value;
      if (!employeeId) { msg.textContent = 'اختر موظفًا'; msg.style.color = 'var(--danger)'; return; }
      btn.disabled = true;
      try {
        await window.API.apiRequest('/hr/attendance', {
          method: 'POST',
          body: {
            employee_id: employeeId,
            date: new Date(document.getElementById('attDate').value).toISOString(),
            status: document.getElementById('attStatus').value,
            late_minutes: Number(document.getElementById('attLateMin').value) || 0,
          },
        });
        msg.textContent = 'تم التسجيل بنجاح'; msg.style.color = 'var(--success)';
        setTimeout(() => pages.attendance(), 700);
      } catch (err) { msg.textContent = err.message || 'تعذّر التسجيل'; msg.style.color = 'var(--danger)'; btn.disabled = false; }
    });
  },

  async leaves() {
    let employeesList = [];
    let leaveTypes = [];
    let requests = [];
    try { employeesList = await window.API.apiRequest('/hr/employees', { params: branchParam() }); } catch (_) {}
    try { leaveTypes = await window.API.apiRequest('/hr/leave-types'); } catch (_) {}
    try { requests = await window.API.apiRequest('/hr/leave-requests'); } catch (_) {}
    const empNameById = Object.fromEntries(employeesList.map((e) => [e.id, e.full_name]));
    const leaveTypeNameById = Object.fromEntries(leaveTypes.map((t) => [t.id, t.name]));

    content.innerHTML = pageHeader('الإجازات', 'طلب إجازة يذهب للموافقة قبل أن يؤثر على الرصيد', { page: 'hrHub', label: 'الموظفون والرواتب' });
    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;margin-bottom:20px;">
        <h3 style="margin:0 0 16px;font-size:15px;">طلب إجازة جديد</h3>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px;">
          <div class="field"><label>الموظف</label><select id="lvEmployee">${employeesList.map((e) => `<option value="${esc(e.id)}">${esc(e.full_name)}</option>`).join('')}</select></div>
          <div class="field"><label>نوع الإجازة</label><select id="lvType">${leaveTypes.map((t) => `<option value="${esc(t.id)}">${esc(t.name)}</option>`).join('')}</select></div>
          <div class="field"><label>من تاريخ</label><input type="date" id="lvFrom" /></div>
          <div class="field"><label>إلى تاريخ</label><input type="date" id="lvTo" /></div>
          <div class="field"><label>عدد الأيام</label><input type="number" id="lvDays" min="1" step="1" value="1" /></div>
          <div class="field"><label>السبب (اختياري)</label><input type="text" id="lvReason" /></div>
        </div>
        <div id="lvMsg" style="font-size:13px;margin-bottom:10px;"></div>
        <button type="button" class="btn btn-primary" id="lvSaveBtn">إرسال الطلب</button>
      </div>
      <div id="lvTableWrap"></div>
    `);

    function renderLeavesTable(list) {
      document.getElementById('lvTableWrap').innerHTML = `
        <div class="table-wrap"><table class="data-table">
          <thead><tr><th>الموظف</th><th>النوع</th><th>من</th><th>إلى</th><th>الأيام</th><th>الحالة</th><th></th></tr></thead>
          <tbody>${list.length ? list.map((r) => `
            <tr>
              <td>${esc(empNameById[r.employee_id] || '—')}</td>
              <td>${esc(leaveTypeNameById[r.leave_type_id] || '—')}</td>
              <td>${fmtDate(r.start_date)}</td><td>${fmtDate(r.end_date)}</td>
              <td class="num">${r.days_count}</td>
              <td>${badge(r.status)}</td>
              <td>${r.status === 'PENDING' ? `<button class="btn btn-primary" data-approve-leave="${esc(r.id)}" style="padding:4px 10px;font-size:12px;margin-left:4px;">موافقة</button><button class="btn btn-ghost" data-reject-leave="${esc(r.id)}" style="padding:4px 10px;font-size:12px;">رفض</button>` : ''}</td>
            </tr>
          `).join('') : `<tr><td colspan="7" class="loading-row">لا توجد طلبات</td></tr>`}</tbody>
        </table></div>
      `;
      document.getElementById('lvTableWrap').addEventListener('click', async (e) => {
        const approveBtn = e.target.closest('[data-approve-leave]');
        const rejectBtn = e.target.closest('[data-reject-leave]');
        if (approveBtn) { await window.API.apiRequest(`/hr/leave-requests/${approveBtn.dataset.approveLeave}/approve`, { method: 'POST' }); pages.leaves(); }
        else if (rejectBtn) { await window.API.apiRequest(`/hr/leave-requests/${rejectBtn.dataset.rejectLeave}/reject`, { method: 'POST' }); pages.leaves(); }
      });
    }
    renderLeavesTable(requests);

    document.getElementById('lvSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('lvMsg');
      const btn = document.getElementById('lvSaveBtn');
      const employeeId = document.getElementById('lvEmployee').value;
      const from = document.getElementById('lvFrom').value;
      const to = document.getElementById('lvTo').value;
      const days = document.getElementById('lvDays').value;
      if (!employeeId || !from || !to) { msg.textContent = 'الموظف والتواريخ مطلوبة'; msg.style.color = 'var(--danger)'; return; }
      btn.disabled = true;
      try {
        await window.API.apiRequest('/hr/leave-requests', {
          method: 'POST',
          body: {
            employee_id: employeeId,
            leave_type_id: document.getElementById('lvType').value,
            start_date: new Date(from).toISOString(),
            end_date: new Date(to).toISOString(),
            days_count: Number(days) || 1,
            reason: document.getElementById('lvReason').value.trim() || null,
          },
        });
        msg.textContent = 'تم إرسال الطلب بنجاح'; msg.style.color = 'var(--success)';
        setTimeout(() => pages.leaves(), 700);
      } catch (err) { msg.textContent = err.message || 'تعذّر الإرسال'; msg.style.color = 'var(--danger)'; btn.disabled = false; }
    });
  },

  async loans() {
    let employeesList = [];
    let loansList = [];
    try { employeesList = await window.API.apiRequest('/hr/employees', { params: branchParam() }); } catch (_) {}
    try { loansList = await window.API.apiRequest('/hr/loans'); } catch (_) {}
    const empNameById = Object.fromEntries(employeesList.map((e) => [e.id, e.full_name]));

    content.innerHTML = pageHeader('السلف والقروض', 'القسط يُخصَم تلقائيًا من كل مسير راتب حتى تنتهي السلفة - لا تُحتسب مصروفًا عند صرفها', { page: 'hrHub', label: 'الموظفون والرواتب' });
    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;margin-bottom:20px;">
        <h3 style="margin:0 0 16px;font-size:15px;">سلفة جديدة</h3>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px;">
          <div class="field"><label>الموظف</label><select id="loanEmployee">${employeesList.map((e) => `<option value="${esc(e.id)}">${esc(e.full_name)}</option>`).join('')}</select></div>
          <div class="field"><label>المبلغ (دينار)</label><input type="number" id="loanAmount" min="1" step="1" /></div>
          <div class="field"><label>عدد الأقساط</label><input type="number" id="loanInstallments" min="1" step="1" value="1" /></div>
        </div>
        <div id="loanMsg" style="font-size:13px;margin-bottom:10px;"></div>
        <button type="button" class="btn btn-primary" id="loanSaveBtn">صرف السلفة</button>
      </div>
      <div class="table-wrap"><table class="data-table">
        <thead><tr><th>الموظف</th><th>المبلغ</th><th>تاريخ الصرف</th><th>الأقساط</th><th>القسط الشهري</th><th>المتبقي</th><th>الحالة</th></tr></thead>
        <tbody>${loansList.length ? loansList.map((l) => `<tr><td>${esc(empNameById[l.employee_id] || '—')}</td><td class="num">${fmtMoney(l.amount)}</td><td>${fmtDate(l.issue_date)}</td><td class="num">${l.installments_count}</td><td class="num">${fmtMoney(l.installment_amount)}</td><td class="num" style="font-weight:700;">${fmtMoney(l.remaining_balance)}</td><td>${badge(l.status)}</td></tr>`).join('') : `<tr><td colspan="7" class="loading-row">لا توجد سلف</td></tr>`}</tbody>
      </table></div>
    `);
    document.getElementById('loanSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('loanMsg');
      const btn = document.getElementById('loanSaveBtn');
      const employeeId = document.getElementById('loanEmployee').value;
      const amount = document.getElementById('loanAmount').value;
      const installments = document.getElementById('loanInstallments').value;
      if (!employeeId || !amount || Number(amount) <= 0 || !Number.isInteger(Number(amount))) { msg.textContent = 'الموظف والمبلغ (رقم صحيح) مطلوبان'; msg.style.color = 'var(--danger)'; return; }
      btn.disabled = true;
      try {
        await window.API.apiRequest('/hr/loans', { method: 'POST', body: { employee_id: employeeId, amount: Number(amount), installments_count: Number(installments) || 1 } });
        msg.textContent = 'تم صرف السلفة بنجاح'; msg.style.color = 'var(--success)';
        setTimeout(() => pages.loans(), 700);
      } catch (err) { msg.textContent = err.message || 'تعذّر الصرف'; msg.style.color = 'var(--danger)'; btn.disabled = false; }
    });
  },

  async bonuses() {
    let employeesList = [];
    let list = [];
    try { employeesList = await window.API.apiRequest('/hr/employees', { params: branchParam() }); } catch (_) {}
    try { list = await window.API.apiRequest('/hr/bonuses'); } catch (_) {}
    const empNameById = Object.fromEntries(employeesList.map((e) => [e.id, e.full_name]));
    const now = new Date();
    const currentMonth = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`;

    content.innerHTML = pageHeader('المكافآت والحوافز', 'تُضاف تلقائيًا لمسير راتب نفس الشهر المحدَّد', { page: 'hrHub', label: 'الموظفون والرواتب' });
    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;margin-bottom:20px;">
        <h3 style="margin:0 0 16px;font-size:15px;">مكافأة جديدة</h3>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px;">
          <div class="field"><label>الموظف</label><select id="bnEmployee">${employeesList.map((e) => `<option value="${esc(e.id)}">${esc(e.full_name)}</option>`).join('')}</select></div>
          <div class="field"><label>النوع</label>
            <select id="bnType"><option value="FIXED">ثابتة</option><option value="PERFORMANCE">أداء</option><option value="COMMISSION">عمولة</option><option value="SPECIAL">خاصة</option></select>
          </div>
          <div class="field"><label>المبلغ (دينار)</label><input type="number" id="bnAmount" min="1" step="1" /></div>
          <div class="field"><label>الشهر (مسير الراتب)</label><input type="month" id="bnMonth" value="${currentMonth}" /></div>
          <div class="field" style="grid-column:1/-1;"><label>السبب (اختياري)</label><input type="text" id="bnReason" /></div>
        </div>
        <div id="bnMsg" style="font-size:13px;margin-bottom:10px;"></div>
        <button type="button" class="btn btn-primary" id="bnSaveBtn">إضافة</button>
      </div>
      <div class="table-wrap"><table class="data-table">
        <thead><tr><th>الموظف</th><th>النوع</th><th>المبلغ</th><th>الشهر</th><th>السبب</th></tr></thead>
        <tbody>${list.length ? list.map((b) => `<tr><td>${esc(empNameById[b.employee_id] || '—')}</td><td>${esc(b.type)}</td><td class="num">${fmtMoney(b.amount)}</td><td>${esc(b.payroll_month)}</td><td>${esc(b.reason || '—')}</td></tr>`).join('') : `<tr><td colspan="5" class="loading-row">لا توجد مكافآت</td></tr>`}</tbody>
      </table></div>
    `);
    document.getElementById('bnSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('bnMsg');
      const btn = document.getElementById('bnSaveBtn');
      const employeeId = document.getElementById('bnEmployee').value;
      const amount = document.getElementById('bnAmount').value;
      if (!employeeId || !amount || Number(amount) <= 0 || !Number.isInteger(Number(amount))) { msg.textContent = 'الموظف والمبلغ (رقم صحيح) مطلوبان'; msg.style.color = 'var(--danger)'; return; }
      btn.disabled = true;
      try {
        await window.API.apiRequest('/hr/bonuses', { method: 'POST', body: { employee_id: employeeId, type: document.getElementById('bnType').value, amount: Number(amount), payroll_month: document.getElementById('bnMonth').value, reason: document.getElementById('bnReason').value.trim() || null } });
        msg.textContent = 'تمت الإضافة بنجاح'; msg.style.color = 'var(--success)';
        setTimeout(() => pages.bonuses(), 700);
      } catch (err) { msg.textContent = err.message || 'تعذّرت الإضافة'; msg.style.color = 'var(--danger)'; btn.disabled = false; }
    });
  },

  async penalties() {
    let employeesList = [];
    let list = [];
    try { employeesList = await window.API.apiRequest('/hr/employees', { params: branchParam() }); } catch (_) {}
    try { list = await window.API.apiRequest('/hr/penalties'); } catch (_) {}
    const empNameById = Object.fromEntries(employeesList.map((e) => [e.id, e.full_name]));
    const now = new Date();
    const currentMonth = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`;

    content.innerHTML = pageHeader('العقوبات والخصومات', 'تُخصَم تلقائيًا من مسير راتب نفس الشهر المحدَّد', { page: 'hrHub', label: 'الموظفون والرواتب' });
    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;margin-bottom:20px;">
        <h3 style="margin:0 0 16px;font-size:15px;">عقوبة/خصم جديد</h3>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px;">
          <div class="field"><label>الموظف</label><select id="pnEmployee">${employeesList.map((e) => `<option value="${esc(e.id)}">${esc(e.full_name)}</option>`).join('')}</select></div>
          <div class="field"><label>النوع</label>
            <select id="pnType"><option value="WARNING">إنذار (بلا خصم مالي)</option><option value="DAY_DEDUCTION">خصم يوم</option><option value="AMOUNT_DEDUCTION">خصم مبلغ</option><option value="SUSPENSION">إيقاف</option></select>
          </div>
          <div class="field"><label>المبلغ (دينار، صفر للإنذار)</label><input type="number" id="pnAmount" min="0" step="1" value="0" /></div>
          <div class="field"><label>الشهر (مسير الراتب)</label><input type="month" id="pnMonth" value="${currentMonth}" /></div>
          <div class="field" style="grid-column:1/-1;"><label>السبب</label><input type="text" id="pnReason" /></div>
        </div>
        <div id="pnMsg" style="font-size:13px;margin-bottom:10px;"></div>
        <button type="button" class="btn btn-primary" id="pnSaveBtn">إضافة</button>
      </div>
      <div class="table-wrap"><table class="data-table">
        <thead><tr><th>الموظف</th><th>النوع</th><th>المبلغ</th><th>الشهر</th><th>السبب</th></tr></thead>
        <tbody>${list.length ? list.map((p) => `<tr><td>${esc(empNameById[p.employee_id] || '—')}</td><td>${esc(p.type)}</td><td class="num">${fmtMoney(p.amount)}</td><td>${esc(p.payroll_month)}</td><td>${esc(p.reason || '—')}</td></tr>`).join('') : `<tr><td colspan="5" class="loading-row">لا توجد عقوبات</td></tr>`}</tbody>
      </table></div>
    `);
    document.getElementById('pnSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('pnMsg');
      const btn = document.getElementById('pnSaveBtn');
      const employeeId = document.getElementById('pnEmployee').value;
      if (!employeeId) { msg.textContent = 'اختر موظفًا'; msg.style.color = 'var(--danger)'; return; }
      btn.disabled = true;
      try {
        await window.API.apiRequest('/hr/penalties', { method: 'POST', body: { employee_id: employeeId, type: document.getElementById('pnType').value, amount: Number(document.getElementById('pnAmount').value) || 0, payroll_month: document.getElementById('pnMonth').value, reason: document.getElementById('pnReason').value.trim() || null } });
        msg.textContent = 'تمت الإضافة بنجاح'; msg.style.color = 'var(--success)';
        setTimeout(() => pages.penalties(), 700);
      } catch (err) { msg.textContent = err.message || 'تعذّرت الإضافة'; msg.style.color = 'var(--danger)'; btn.disabled = false; }
    });
  },

  async allowances() {
    let employeesList = [];
    let list = [];
    try { employeesList = await window.API.apiRequest('/hr/employees', { params: branchParam() }); } catch (_) {}
    try { list = await window.API.apiRequest('/hr/allowances'); } catch (_) {}
    const empNameById = Object.fromEntries(employeesList.map((e) => [e.id, e.full_name]));

    content.innerHTML = pageHeader('البدلات والمخصصات', 'بدل ثابت شهري متكرر (سكن/نقل/طعام...) - يُضاف تلقائيًا لكل مسير راتب طالما فعّال', { page: 'hrHub', label: 'الموظفون والرواتب' });
    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;margin-bottom:20px;">
        <h3 style="margin:0 0 16px;font-size:15px;">بدل جديد</h3>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px;">
          <div class="field"><label>الموظف</label><select id="alEmployee">${employeesList.map((e) => `<option value="${esc(e.id)}">${esc(e.full_name)}</option>`).join('')}</select></div>
          <div class="field"><label>النوع</label>
            <select id="alType"><option value="POSITION">مخصص منصب</option><option value="TRANSPORT">نقل</option><option value="HOUSING">سكن</option><option value="FOOD">طعام</option><option value="HAZARD">خطورة</option><option value="PHONE">هاتف</option><option value="OTHER">أخرى</option></select>
          </div>
          <div class="field"><label>المبلغ الشهري (دينار)</label><input type="number" id="alAmount" min="1" step="1" /></div>
        </div>
        <div id="alMsg" style="font-size:13px;margin-bottom:10px;"></div>
        <button type="button" class="btn btn-primary" id="alSaveBtn">إضافة</button>
      </div>
      <div class="table-wrap"><table class="data-table">
        <thead><tr><th>الموظف</th><th>النوع</th><th>المبلغ الشهري</th><th>الحالة</th></tr></thead>
        <tbody>${list.length ? list.map((a) => `<tr><td>${esc(empNameById[a.employee_id] || '—')}</td><td>${esc(a.type)}</td><td class="num">${fmtMoney(a.amount)}</td><td>${a.is_active ? 'فعّال' : 'موقوف'}</td></tr>`).join('') : `<tr><td colspan="4" class="loading-row">لا توجد بدلات</td></tr>`}</tbody>
      </table></div>
    `);
    document.getElementById('alSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('alMsg');
      const btn = document.getElementById('alSaveBtn');
      const employeeId = document.getElementById('alEmployee').value;
      const amount = document.getElementById('alAmount').value;
      if (!employeeId || !amount || Number(amount) <= 0 || !Number.isInteger(Number(amount))) { msg.textContent = 'الموظف والمبلغ (رقم صحيح) مطلوبان'; msg.style.color = 'var(--danger)'; return; }
      btn.disabled = true;
      try {
        await window.API.apiRequest('/hr/allowances', { method: 'POST', body: { employee_id: employeeId, type: document.getElementById('alType').value, amount: Number(amount) } });
        msg.textContent = 'تمت الإضافة بنجاح'; msg.style.color = 'var(--success)';
        setTimeout(() => pages.allowances(), 700);
      } catch (err) { msg.textContent = err.message || 'تعذّرت الإضافة'; msg.style.color = 'var(--danger)'; btn.disabled = false; }
    });
  },

  async overtime() {
    let employeesList = [];
    let list = [];
    try { employeesList = await window.API.apiRequest('/hr/employees', { params: branchParam() }); } catch (_) {}
    try { list = await window.API.apiRequest('/hr/overtime'); } catch (_) {}
    const empNameById = Object.fromEntries(employeesList.map((e) => [e.id, e.full_name]));
    const now = new Date();
    const currentMonth = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`;

    content.innerHTML = pageHeader('العمل الإضافي', 'عدد الساعات × سعر الساعة - يُضاف تلقائيًا لمسير راتب نفس الشهر المحدَّد', { page: 'hrHub', label: 'الموظفون والرواتب' });
    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;margin-bottom:20px;">
        <h3 style="margin:0 0 16px;font-size:15px;">تسجيل عمل إضافي</h3>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px;">
          <div class="field"><label>الموظف</label><select id="otEmployee">${employeesList.map((e) => `<option value="${esc(e.id)}">${esc(e.full_name)}</option>`).join('')}</select></div>
          <div class="field"><label>عدد الساعات</label><input type="number" id="otHours" min="1" step="1" /></div>
          <div class="field"><label>سعر الساعة (دينار)</label><input type="number" id="otRate" min="1" step="1" /></div>
          <div class="field"><label>الشهر (مسير الراتب)</label><input type="month" id="otMonth" value="${currentMonth}" /></div>
        </div>
        <div id="otMsg" style="font-size:13px;margin-bottom:10px;"></div>
        <button type="button" class="btn btn-primary" id="otSaveBtn">تسجيل</button>
      </div>
      <div class="table-wrap"><table class="data-table">
        <thead><tr><th>الموظف</th><th>الساعات</th><th>سعر الساعة</th><th>الإجمالي</th><th>الشهر</th></tr></thead>
        <tbody>${list.length ? list.map((o) => `<tr><td>${esc(empNameById[o.employee_id] || '—')}</td><td class="num">${o.hours}</td><td class="num">${fmtMoney(o.rate_per_hour)}</td><td class="num" style="font-weight:700;">${fmtMoney(Number(o.hours) * Number(o.rate_per_hour))}</td><td>${esc(o.payroll_month)}</td></tr>`).join('') : `<tr><td colspan="5" class="loading-row">لا توجد سجلات</td></tr>`}</tbody>
      </table></div>
    `);
    document.getElementById('otSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('otMsg');
      const btn = document.getElementById('otSaveBtn');
      const employeeId = document.getElementById('otEmployee').value;
      const hours = document.getElementById('otHours').value;
      const rate = document.getElementById('otRate').value;
      if (!employeeId || !hours || !rate) { msg.textContent = 'كل الحقول مطلوبة'; msg.style.color = 'var(--danger)'; return; }
      btn.disabled = true;
      try {
        await window.API.apiRequest('/hr/overtime', { method: 'POST', body: { employee_id: employeeId, hours: Number(hours), rate_per_hour: Number(rate), payroll_month: document.getElementById('otMonth').value } });
        msg.textContent = 'تم التسجيل بنجاح'; msg.style.color = 'var(--success)';
        setTimeout(() => pages.overtime(), 700);
      } catch (err) { msg.textContent = err.message || 'تعذّر التسجيل'; msg.style.color = 'var(--danger)'; btn.disabled = false; }
    });
  },

  async payrollRuns() {
    let branchesList = [];
    let runs = [];
    let employeesList = [];
    try { branchesList = await window.API.apiRequest('/branches'); } catch (_) {}
    try { runs = await window.API.apiRequest('/hr/payroll-runs'); } catch (_) {}
    try { employeesList = await window.API.apiRequest('/hr/employees'); } catch (_) {}
    const branchesMap = await getBranchesMap();
    const empNameById = Object.fromEntries(employeesList.map((e) => [e.id, e.full_name]));
    const now = new Date();
    const currentMonth = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`;

    content.innerHTML = pageHeader('مسير الرواتب', 'DRAFT (مسودة بلا أثر محاسبي) → معتمد (يرحّل قيدًا محاسبيًا) → مصروف (يُخصَم من الصندوق فعليًا)', { page: 'hrHub', label: 'الموظفون والرواتب' });

    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;margin-bottom:20px;max-width:520px;">
        <h3 style="margin:0 0 16px;font-size:15px;">توليد مسير جديد</h3>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px;">
          <div class="field"><label>الشهر</label><input type="month" id="prMonth" value="${currentMonth}" /></div>
          <div class="field"><label>الفرع (اختياري - فارغ = كل الفروع)</label><select id="prBranch"><option value="">كل الفروع</option>${branchesList.map((b) => `<option value="${esc(b.id)}">${esc(b.name)}</option>`).join('')}</select></div>
        </div>
        <div id="prGenMsg" style="font-size:13px;margin-bottom:10px;"></div>
        <button type="button" class="btn btn-primary" id="prGenBtn">توليد المسير</button>
      </div>
      <div id="prRunsWrap"></div>
    `);

    function renderRunsList() {
      document.getElementById('prRunsWrap').innerHTML = `
        <div class="table-wrap"><table class="data-table">
          <thead><tr><th>الشهر</th><th>الفرع</th><th>عدد الموظفين</th><th>إجمالي الصافي</th><th>الحالة</th><th></th></tr></thead>
          <tbody>${runs.length ? runs.map((r) => {
            const total = (r.lines || []).reduce((acc, l) => acc + Number(l.net_salary), 0);
            return `
              <tr>
                <td>${esc(r.month)}</td>
                <td>${esc(branchesMap[r.branch_id] || 'كل الفروع')}</td>
                <td class="num">${(r.lines || []).length}</td>
                <td class="num" style="font-weight:700;">${fmtMoney(total)}</td>
                <td>${badge(r.status)}</td>
                <td>
                  <button class="btn btn-ghost" data-view-run="${esc(r.id)}" style="padding:4px 10px;font-size:12px;">عرض التفاصيل</button>
                  <button class="btn btn-ghost" data-print-run="${esc(r.id)}" data-print-run-month="${esc(r.month)}" style="padding:4px 10px;font-size:12px;">طباعة PDF</button>
                  ${r.status === 'DRAFT' ? `<button class="btn btn-primary" data-approve-run="${esc(r.id)}" style="padding:4px 10px;font-size:12px;">اعتماد</button>` : ''}
                  ${r.status === 'APPROVED' ? `<button class="btn btn-primary" data-pay-run="${esc(r.id)}" style="padding:4px 10px;font-size:12px;">صرف</button>` : ''}
                </td>
              </tr>
            `;
          }).join('') : `<tr><td colspan="6" class="loading-row">لا توجد مسيرات رواتب بعد</td></tr>`}</tbody>
        </table></div>
      `;
      document.getElementById('prRunsWrap').addEventListener('click', async (e) => {
        const viewBtn = e.target.closest('[data-view-run]');
        const printBtn = e.target.closest('[data-print-run]');
        const approveBtn = e.target.closest('[data-approve-run]');
        const payBtn = e.target.closest('[data-pay-run]');
        if (viewBtn) {
          const run = runs.find((r) => r.id === viewBtn.dataset.viewRun);
          const linesHtml = (run.lines || []).map((l) => `
            <tr><td>${esc(empNameById[l.employee_id] || '—')}</td><td class="num">${fmtMoney(l.basic_salary)}</td><td class="num">${fmtMoney(l.total_allowances)}</td><td class="num">${fmtMoney(l.total_overtime)}</td><td class="num">${fmtMoney(l.total_bonuses)}</td><td class="num">${fmtMoney(l.total_deductions)}</td><td class="num" style="font-weight:700;">${fmtMoney(l.net_salary)}</td></tr>
          `).join('');
          showDetailModal(`مسير رواتب ${run.month}`, `
            <div class="table-wrap"><table class="data-table">
              <thead><tr><th>الموظف</th><th>الأساسي</th><th>البدلات</th><th>الإضافي</th><th>المكافآت</th><th>الخصومات</th><th>الصافي</th></tr></thead>
              <tbody>${linesHtml}</tbody>
            </table></div>
          `);
        } else if (printBtn) {
          printBtn.disabled = true;
          try {
            await downloadBlobFile(`/hr/payroll-runs/${printBtn.dataset.printRun}/pdf`, `payroll-${printBtn.dataset.printRunMonth}.pdf`);
          } catch (err) {
            alert(err.message || 'تعذّر توليد ملف PDF');
          } finally {
            printBtn.disabled = false;
          }
        } else if (approveBtn) {
          if (!confirm('اعتماد هذا المسير سيرحّل قيدًا محاسبيًا فوريًا (مصروف رواتب مدين / رواتب مستحقة دائن). متابعة؟')) return;
          try { await window.API.apiRequest(`/hr/payroll-runs/${approveBtn.dataset.approveRun}/approve`, { method: 'POST' }); pages.payrollRuns(); } catch (err) { alert(err.message || 'تعذّر الاعتماد'); }
        } else if (payBtn) {
          if (!confirm('صرف هذا المسير سيخصم المبلغ فعليًا من صندوق الفرع. متابعة؟')) return;
          try { await window.API.apiRequest(`/hr/payroll-runs/${payBtn.dataset.payRun}/pay`, { method: 'POST' }); pages.payrollRuns(); } catch (err) { alert(err.message || 'تعذّر الصرف'); }
        }
      });
    }
    renderRunsList();

    document.getElementById('prGenBtn').addEventListener('click', async () => {
      const msg = document.getElementById('prGenMsg');
      const btn = document.getElementById('prGenBtn');
      btn.disabled = true;
      try {
        await window.API.apiRequest('/hr/payroll-runs', { method: 'POST', body: { month: document.getElementById('prMonth').value, branch_id: document.getElementById('prBranch').value || null } });
        msg.textContent = 'تم توليد المسير بنجاح'; msg.style.color = 'var(--success)';
        setTimeout(() => pages.payrollRuns(), 700);
      } catch (err) { msg.textContent = err.message || 'تعذّر التوليد'; msg.style.color = 'var(--danger)'; btn.disabled = false; }
    });
  },

  async hrSettings() {
    content.innerHTML = pageHeader('إعدادات الرواتب', 'إعدادات عامة لسير عمل الموارد البشرية - قيد الإضافة تدريجيًا', { page: 'hrHub', label: 'الموظفون والرواتب' });
    content.insertAdjacentHTML('beforeend', noteBox('هذي الصفحة قيد البناء. لو عندك إعدادات محددة تحتاجها، أخبرني وأبنيها بخطوة قادمة.'));
  },

  async expenses() {
    let branchesList = [];
    let categoriesList = [];
    let costCentersList = [];
    let vendorsList = [];
    let expensesList = [];
    let summary = { this_month_total: 0, last_month_total: 0, total_count: 0, top_category_name: null, top_category_amount: 0 };
    try { branchesList = await window.API.apiRequest('/branches'); } catch (_) { branchesList = []; }
    try { categoriesList = await window.API.apiRequest('/expenses/categories'); } catch (_) { categoriesList = []; }
    try { costCentersList = await window.API.apiRequest('/expenses/cost-centers'); } catch (_) { costCentersList = []; }
    try { vendorsList = await window.API.apiRequest('/expenses/vendors'); } catch (_) { vendorsList = []; }
    try { expensesList = await window.API.apiRequest('/expenses', { params: branchParam() }); } catch (_) { expensesList = []; }
    try { summary = await window.API.apiRequest('/expenses/summary', { params: branchParam() }); } catch (_) { /* تجاهل */ }

    const branchNameById = Object.fromEntries(branchesList.map((b) => [b.id, b.name]));
    const categoryById = Object.fromEntries(categoriesList.map((c) => [c.id, c]));
    const mainCategories = categoriesList.filter((c) => !c.parent_id);
    const vendorNameById = Object.fromEntries(vendorsList.map((v) => [v.id, v.name]));
    const paymentMethodLabel = (m) => (m === 'BANK_TRANSFER' ? 'حوالة بنكية' : 'نقدي');
    const TILE_COLORS = ['#DC2626', '#2563EB', '#16A34A', '#0F9B8E', '#7C3AED', '#EA580C', '#0891B2', '#65A30D', '#DB2777', '#4F46E5', '#CA8A04', '#059669', '#9333EA', '#475569'];

    content.innerHTML = pageHeader('المصروفات', 'تسجيل وتصنيف المصروفات التشغيلية - كل فئة مربوطة بحسابها المحاسبي تلقائيًا', { page: 'financeHub', label: 'المالية' });

    // بطاقات الفئات الرئيسية - الضغط على أي وحدة يحدّد نفس الفئة بنموذج الإضافة تحتها مباشرة
    content.insertAdjacentHTML('beforeend', `
      <div class="field" style="margin-bottom:10px;">
        <label>فئات المصروفات - اضغط فئة للبدء بتسجيل مصروف منها</label>
        <div style="display:grid;grid-template-columns:repeat(auto-fill, minmax(110px, 1fr));gap:12px;">
          ${mainCategories.map((c, idx) => `
            <button type="button" class="btn-ghost exp-category-tile" data-category-id="${esc(c.id)}" style="display:flex;flex-direction:column;align-items:center;gap:8px;padding:14px 8px;border-radius:var(--radius);cursor:pointer;">
              <span style="width:40px;height:40px;border-radius:50%;background:${TILE_COLORS[idx % TILE_COLORS.length]};display:flex;align-items:center;justify-content:center;color:white;font-weight:800;font-size:17px;">${esc(c.name.slice(0, 1))}</span>
              <span style="font-size:13.5px;font-weight:600;text-align:center;">${esc(c.name)}</span>
            </button>
          `).join('')}
        </div>
      </div>
    `);

    // بطاقات KPI
    content.insertAdjacentHTML('beforeend', `
      <div style="display:grid;grid-template-columns:repeat(auto-fit, minmax(160px, 1fr));gap:14px;margin:18px 0;">
        <div class="card" style="padding:16px;">
          <div style="font-size:13.5px;color:var(--text-muted);margin-bottom:6px;">إجمالي المصروفات</div>
          <div class="num" style="font-size:22.5px;font-weight:800;">${fmtMoney(summary.this_month_total)}</div>
        </div>
        <div class="card" style="padding:16px;">
          <div style="font-size:13.5px;color:var(--text-muted);margin-bottom:6px;">هذا الشهر</div>
          <div class="num" style="font-size:22.5px;font-weight:800;color:var(--accent);">${fmtMoney(summary.this_month_total)}</div>
        </div>
        <div class="card" style="padding:16px;">
          <div style="font-size:13.5px;color:var(--text-muted);margin-bottom:6px;">الشهر السابق</div>
          <div class="num" style="font-size:22.5px;font-weight:800;">${fmtMoney(summary.last_month_total)}</div>
        </div>
        <div class="card" style="padding:16px;">
          <div style="font-size:13.5px;color:var(--text-muted);margin-bottom:6px;">أعلى فئة مصروف</div>
          <div style="font-size:17px;font-weight:700;">${esc(summary.top_category_name || '—')}</div>
          <div class="num" style="font-size:13.5px;color:var(--text-muted);">${fmtMoney(summary.top_category_amount)}</div>
        </div>
        <div class="card" style="padding:16px;">
          <div style="font-size:13.5px;color:var(--text-muted);margin-bottom:6px;">عدد الحركات</div>
          <div class="num" style="font-size:22.5px;font-weight:800;">${summary.total_count}</div>
        </div>
      </div>
    `);

    // نموذج إضافة مصروف
    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;margin-bottom:20px;">
        <h3 style="margin:0 0 16px;font-size:17px;">مصروف جديد</h3>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:14px;">
          <div class="field">
            <label>الفئة الرئيسية</label>
            <select id="expMainCategory">
              <option value="">— اختر الفئة —</option>
              ${mainCategories.map((c) => `<option value="${esc(c.id)}">${esc(c.name)}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>الفئة الفرعية (اختياري)</label>
            <select id="expSubCategory" disabled>
              <option value="">— اختر الفئة الرئيسية أولاً —</option>
            </select>
          </div>
          <div class="field">
            <label>الفرع</label>
            <select id="expBranch">
              <option value="">— اختر الفرع —</option>
              ${branchesList.map((b) => `<option value="${esc(b.id)}">${esc(b.name)}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>التاريخ</label>
            <input type="date" id="expDate" value="${new Date().toISOString().slice(0, 10)}" />
          </div>
          <div class="field">
            <label>المبلغ (دينار)</label>
            <input type="number" id="expAmount" min="1" step="1" />
          </div>
          <div class="field">
            <label>طريقة الدفع</label>
            <select id="expPaymentMethod">
              <option value="CASH">نقدي</option>
              <option value="BANK_TRANSFER">حوالة بنكية</option>
            </select>
          </div>
          <div class="field" style="position:relative;">
            <label>جهة المصروف / المورّد (اختياري — اكتب للبحث، مستقلّة عن موردي المشتريات)</label>
            <input type="text" id="expVendorSearch" placeholder="اكتب اسم الجهة للبحث، أو اسم جديد لإضافته..." autocomplete="off" />
            <input type="hidden" id="expVendorId" />
            <div id="expVendorSuggestions" style="display:none;position:absolute;top:calc(100% + 4px);right:0;left:0;z-index:80;background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);max-height:200px;overflow:auto;box-shadow:var(--shadow);"></div>
          </div>
          <div class="field">
            <label>نوع المستند الداعم</label>
            <select id="expDocumentType">
              <option value="RECEIPT">وصل</option>
              <option value="PAYMENT_VOUCHER">سند صرف</option>
              <option value="ACCOUNT_STATEMENT">قائمة حساب</option>
              <option value="SPECIAL_APPROVAL">موافقة خاصة</option>
              <option value="OFFICIAL_LETTER">كتاب رسمي من المقر</option>
            </select>
          </div>
          <div class="field">
            <label>رقم المستند (اختياري)</label>
            <input type="text" id="expReceiptNumber" placeholder="مثلاً: RCPT-000123" />
          </div>
          <div class="field">
            <label>مركز التكلفة (اختياري)</label>
            <select id="expCostCenter">
              <option value="">— بدون مركز تكلفة —</option>
              ${costCentersList.map((c) => `<option value="${esc(c.id)}">${esc(c.name)}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>الحالة</label>
            <select id="expStatus">
              <option value="APPROVED">معتمد (يُرحَّل محاسبيًا فورًا)</option>
              <option value="DRAFT">مسودة (بانتظار اعتماد لاحق)</option>
            </select>
          </div>
        </div>
        <div class="field" style="margin-bottom:14px;">
          <label>الوصف <span id="expDescRequiredHint" style="display:none;color:var(--danger);">(مطلوب لفئة "مصروفات أخرى")</span></label>
          <input type="text" id="expDescription" placeholder="مثلاً: صيانة دورية للسيارة رقم 12" />
        </div>
        <div id="expMsg" style="font-size:14.5px;margin-bottom:10px;"></div>
        <button type="button" class="btn btn-primary" id="expSaveBtn">تسجيل المصروف</button>
      </div>
    `);

    // فلاتر القائمة
    content.insertAdjacentHTML('beforeend', `
      <div style="display:grid;grid-template-columns:repeat(auto-fit, minmax(150px, 1fr));gap:10px;margin-bottom:14px;">
        <select id="expFilterBranch"><option value="">كل الفروع</option>${branchesList.map((b) => `<option value="${esc(b.id)}">${esc(b.name)}</option>`).join('')}</select>
        <select id="expFilterCategory"><option value="">كل الفئات</option>${categoriesList.map((c) => `<option value="${esc(c.id)}">${esc(c.parent_id ? '— ' : '')}${esc(c.name)}</option>`).join('')}</select>
        <select id="expFilterPayment"><option value="">كل طرق الدفع</option><option value="CASH">نقدي</option><option value="BANK_TRANSFER">حوالة بنكية</option></select>
        <select id="expFilterStatus"><option value="">كل الحالات</option><option value="APPROVED">معتمد</option><option value="DRAFT">مسودة</option></select>
        <input type="text" id="expFilterSearch" placeholder="بحث برقم الإيصال أو الوصف..." />
      </div>
    `);

    content.insertAdjacentHTML('beforeend', `<div id="expTableWrap"></div>`);

    function renderExpensesTable(list) {
      const wrap = document.getElementById('expTableWrap');
      if (!list.length) {
        wrap.innerHTML = `<div class="table-wrap"><table class="data-table"><tbody><tr><td class="loading-row">لا توجد نتائج مطابقة</td></tr></tbody></table></div>`;
        return;
      }
      const rows = list.map((e) => {
        const cat = categoryById[e.category_id];
        return `
          <tr>
            <td>${fmtDate(e.expense_date)}</td>
            <td>${esc(cat ? cat.name : '—')}</td>
            <td>${esc(e.description || '—')}</td>
            <td>${esc(vendorNameById[e.expense_vendor_id] || '—')}</td>
            <td>${esc(e.receipt_number || '—')}</td>
            <td>${paymentMethodLabel(e.payment_method)}</td>
            <td>${esc(branchNameById[e.branch_id] || '—')}</td>
            <td class="num" style="color:var(--danger);font-weight:600;">${fmtMoney(e.amount)}</td>
            <td>${badge(e.status)}</td>
            <td style="white-space:nowrap;">
              ${e.status === 'DRAFT' ? `<button class="btn btn-primary" data-approve-expense="${esc(e.id)}" style="padding:4px 10px;font-size:13.5px;margin-left:4px;">اعتماد</button>` : ''}
              <button class="btn btn-ghost" data-print-expense="${esc(e.id)}" data-print-expense-number="${esc(e.number || e.id)}" style="padding:4px 10px;font-size:13.5px;">معاينة/طباعة</button>
            </td>
          </tr>
        `;
      }).join('');
      wrap.innerHTML = `
        <div class="table-wrap"><table class="data-table">
          <thead><tr><th>التاريخ</th><th>الفئة</th><th>الوصف</th><th>المورّد</th><th>رقم الإيصال</th><th>الدفع</th><th>الفرع</th><th>المبلغ</th><th>الحالة</th><th></th></tr></thead>
          <tbody>${rows}</tbody>
        </table></div>
      `;
    }
    renderExpensesTable(expensesList);

    function applyExpenseFilters() {
      const branchF = document.getElementById('expFilterBranch').value;
      const categoryF = document.getElementById('expFilterCategory').value;
      const paymentF = document.getElementById('expFilterPayment').value;
      const statusF = document.getElementById('expFilterStatus').value;
      const searchF = document.getElementById('expFilterSearch').value.trim().toLowerCase();
      const filtered = expensesList.filter((e) => {
        if (branchF && e.branch_id !== branchF) return false;
        if (categoryF && e.category_id !== categoryF) return false;
        if (paymentF && e.payment_method !== paymentF) return false;
        if (statusF && e.status !== statusF) return false;
        if (searchF) {
          const inReceipt = (e.receipt_number || '').toLowerCase().includes(searchF);
          const inDesc = (e.description || '').toLowerCase().includes(searchF);
          if (!inReceipt && !inDesc) return false;
        }
        return true;
      });
      renderExpensesTable(filtered);
    }
    ['expFilterBranch', 'expFilterCategory', 'expFilterPayment', 'expFilterStatus'].forEach((id) => {
      document.getElementById(id).addEventListener('change', applyExpenseFilters);
    });
    document.getElementById('expFilterSearch').addEventListener('input', applyExpenseFilters);

    // اعتماد مصروف مسودة + معاينة/طباعة PDF (تفويض نقر واحد على حاوية الجدول - يبقى يشتغل
    // حتى بعد إعادة رسم الجدول بالفلاتر لأن المستمع على الحاوية الثابتة، مو الجدول الداخلي)
    document.getElementById('expTableWrap').addEventListener('click', async (e) => {
      const approveBtn = e.target.closest('[data-approve-expense]');
      if (approveBtn) {
        approveBtn.disabled = true;
        try {
          await window.API.apiRequest(`/expenses/${approveBtn.dataset.approveExpense}/approve`, { method: 'POST' });
          pages.expenses();
        } catch (err) {
          alert(err.message || 'تعذّر اعتماد المصروف');
          approveBtn.disabled = false;
        }
        return;
      }
      const printBtn = e.target.closest('[data-print-expense]');
      if (printBtn) {
        printBtn.disabled = true;
        const originalText = printBtn.textContent;
        printBtn.textContent = 'جارٍ التحميل...';
        try {
          await downloadBlobFile(`/expenses/${printBtn.dataset.printExpense}/pdf`, `${printBtn.dataset.printExpenseNumber}.pdf`);
        } catch (err) {
          alert(err.message || 'تعذّر توليد ملف PDF');
        } finally {
          printBtn.disabled = false;
          printBtn.textContent = originalText;
        }
      }
    });

    // بحث كتابي عن جهة المصروف (نفس نمط بحث العميل بفاتورة البيع) - يستعلم /expenses/vendors?q=
    // مباشرة من الباك إند (بدل فلترة قائمة محلية) لأن الجدول قد يكبر لاحقًا عن الـ100 المحمَّلة أولاً
    const expVendorSearchInput = document.getElementById('expVendorSearch');
    const expVendorSuggestions = document.getElementById('expVendorSuggestions');
    let vendorSearchTimer = null;
    expVendorSearchInput.addEventListener('input', () => {
      const q = expVendorSearchInput.value.trim();
      document.getElementById('expVendorId').value = '';
      clearTimeout(vendorSearchTimer);
      if (!q) {
        expVendorSuggestions.style.display = 'none';
        return;
      }
      vendorSearchTimer = setTimeout(async () => {
        try {
          const matches = await window.API.apiRequest('/expenses/vendors', { params: { q } });
          if (!matches.length) {
            expVendorSuggestions.innerHTML = `<div style="padding:10px 12px;font-size:14.5px;color:var(--text-muted);">ما فيه جهة مطابقة - اضغط "تسجيل المصروف" وراح تُضاف الجهة الجديدة تلقائيًا بهذا الاسم</div>`;
          } else {
            expVendorSuggestions.innerHTML = matches.map((v) => `
              <div class="po-item-suggestion" data-vendor-id="${esc(v.id)}" data-vendor-name="${esc(v.name)}" style="padding:9px 12px;cursor:pointer;border-bottom:1px solid var(--border);font-size:14.5px;">
                ${esc(v.name)}${v.phone ? ` <span style="color:var(--text-muted);">— ${esc(v.phone)}</span>` : ''}
              </div>
            `).join('');
          }
          expVendorSuggestions.style.display = 'block';
        } catch (_) {
          expVendorSuggestions.style.display = 'none';
        }
      }, 250);
    });
    expVendorSuggestions.addEventListener('click', (e) => {
      const item = e.target.closest('.po-item-suggestion');
      if (!item) return;
      expVendorSearchInput.value = item.dataset.vendorName;
      document.getElementById('expVendorId').value = item.dataset.vendorId;
      expVendorSuggestions.style.display = 'none';
    });
    expVendorSearchInput.addEventListener('focusout', () => {
      setTimeout(() => { expVendorSuggestions.style.display = 'none'; }, 150);
    });

    // بطاقات الفئات: الضغط يحدّد نفس الفئة بنموذج الإضافة تلقائيًا
    document.querySelectorAll('.exp-category-tile').forEach((tile) => {
      tile.addEventListener('click', () => {
        document.getElementById('expMainCategory').value = tile.dataset.categoryId;
        document.getElementById('expMainCategory').dispatchEvent(new Event('change'));
        document.getElementById('expMainCategory').scrollIntoView({ behavior: 'smooth', block: 'center' });
      });
    });

    // اختيار الفئة الرئيسية يعبّي قائمة الفئات الفرعية التابعة لها فقط
    document.getElementById('expMainCategory').addEventListener('change', (e) => {
      const subSelect = document.getElementById('expSubCategory');
      const subs = categoriesList.filter((c) => c.parent_id === e.target.value);
      if (!e.target.value || !subs.length) {
        subSelect.innerHTML = '<option value="">— لا توجد فئات فرعية —</option>';
        subSelect.disabled = true;
      } else {
        subSelect.innerHTML = '<option value="">— بدون فئة فرعية (استخدم الرئيسية) —</option>' + subs.map((s) => `<option value="${esc(s.id)}">${esc(s.name)}</option>`).join('');
        subSelect.disabled = false;
      }
      // تنبيه وصف إلزامي لفئة "مصروفات أخرى"
      const selectedCat = categoriesList.find((c) => c.id === e.target.value);
      document.getElementById('expDescRequiredHint').style.display = selectedCat && selectedCat.account_code === '32112' ? 'inline' : 'none';
    });

    document.getElementById('expSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('expMsg');
      const btn = document.getElementById('expSaveBtn');
      msg.textContent = '';
      msg.style.color = '';

      const branchId = document.getElementById('expBranch').value;
      const mainCategoryId = document.getElementById('expMainCategory').value;
      const subCategoryId = document.getElementById('expSubCategory').value;
      const categoryId = subCategoryId || mainCategoryId;
      const amount = document.getElementById('expAmount').value;
      const dateValue = document.getElementById('expDate').value;
      const description = document.getElementById('expDescription').value.trim();

      if (!branchId || !categoryId) {
        msg.textContent = 'يجب اختيار الفرع والفئة';
        msg.style.color = 'var(--danger)';
        return;
      }
      if (!amount || Number(amount) <= 0 || !Number.isInteger(Number(amount))) {
        msg.textContent = 'المبلغ يجب أن يكون رقمًا صحيحًا أكبر من صفر';
        msg.style.color = 'var(--danger)';
        return;
      }
      const selectedCat = categoriesList.find((c) => c.id === categoryId);
      if (selectedCat && selectedCat.account_code === '32112' && !description) {
        msg.textContent = 'فئة "مصروفات أخرى" تتطلب كتابة وصف يوضّح طبيعة المصروف';
        msg.style.color = 'var(--danger)';
        return;
      }

      btn.disabled = true;
      try {
        // إذا اختار جهة موجودة من نتائج البحث نستخدم معرّفها مباشرة. غير هيك، لو كتب
        // اسمًا جديدًا (ما طابق أي اقتراح)، ننشئ جهة مصروف جديدة (مستقلة عن موردي
        // المشتريات تمامًا) ثم نستخدم معرّفها بالمصروف
        let vendorId = document.getElementById('expVendorId').value || null;
        const typedVendorName = document.getElementById('expVendorSearch').value.trim();
        if (!vendorId && typedVendorName) {
          const newVendor = await window.API.apiRequest('/expenses/vendors', {
            method: 'POST',
            body: { name: typedVendorName },
          });
          vendorId = newVendor.id;
        }

        await window.API.apiRequest('/expenses', {
          method: 'POST',
          body: {
            branch_id: branchId,
            category_id: categoryId,
            expense_vendor_id: vendorId,
            cost_center_id: document.getElementById('expCostCenter').value || null,
            amount: Number(amount),
            description: description || null,
            receipt_number: document.getElementById('expReceiptNumber').value.trim() || null,
            document_type: document.getElementById('expDocumentType').value,
            payment_method: document.getElementById('expPaymentMethod').value,
            status: document.getElementById('expStatus').value,
            expense_date: dateValue ? new Date(dateValue).toISOString() : null,
          },
        });
        msg.textContent = 'تم تسجيل المصروف بنجاح';
        msg.style.color = 'var(--success)';
        setTimeout(() => pages.expenses(), 700);
      } catch (err) {
        msg.textContent = err.message || 'تعذّر تسجيل المصروف';
        msg.style.color = 'var(--danger)';
        btn.disabled = false;
      }
    });
  },


  async inventory() {
    content.innerHTML = pageHeader('المخزون', 'إدخال رصيد مخزني (افتتاحي أو تسوية) + تنبيهات المخزون المنخفض');

    let branchesList = [];
    let productsList = [];
    try {
      branchesList = await window.API.apiRequest('/branches');
    } catch (_) {
      branchesList = [];
    }
    try {
      productsList = await window.API.apiRequest('/products');
    } catch (_) {
      productsList = [];
    }

    const alertsTableHtml = await renderTable({
      endpoint: '/inventory/alerts',
      params: branchParam(),
      emptyText: 'لا توجد تنبيهات مخزون منخفض حاليًا',
      columns: [
        { label: 'المنتج', key: 'product_name' },
        { label: 'الرصيد الحالي', render: (r) => `<span class="num">${fmtMoney(r.quantity)}</span>` },
        { label: 'حد إعادة الطلب', render: (r) => `<span class="num">${fmtMoney(r.reorder_point)}</span>` },
      ],
    });

    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;max-width:520px;margin-bottom:20px;">
        <h3 style="margin:0 0 16px;font-size:17px;">إدخال رصيد مخزني (زيادة)</h3>
        <p style="margin:0 0 14px;font-size:13.5px;color:var(--text-muted);">لتسجيل رصيد افتتاحي لصنف جديد، أو إضافة كمية بدون فاتورة شراء رسمية (تسوية يدوية).</p>
        <div style="display:flex;flex-direction:column;gap:14px;">
          <div class="field">
            <label>الفرع</label>
            <select id="stBranch">
              <option value="">— اختر الفرع —</option>
              ${branchesList.map((b) => `<option value="${esc(b.id)}">${esc(b.name)}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>المخزن</label>
            <select id="stWarehouse" disabled>
              <option value="">— اختر الفرع أولاً —</option>
            </select>
          </div>
          <div class="field">
            <label>الصنف</label>
            <select id="stProduct">
              <option value="">— اختر الصنف —</option>
              ${productsList.map((p) => `<option value="${esc(p.id)}">${esc(p.name)} (${esc(p.sku)})</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>الكمية المُضافة</label>
            <input type="number" id="stQuantity" min="1" step="1" />
          </div>
          <div id="stockEntryMsg" style="font-size:14.5px;"></div>
          <button type="button" class="btn btn-primary" id="stockEntrySaveBtn">إضافة الرصيد</button>
        </div>
      </div>
    `);

    content.insertAdjacentHTML('beforeend', `<h3 style="margin:20px 0 8px;font-size:15.5px;color:var(--text-muted);">تنبيهات المخزون المنخفض</h3>`);
    content.insertAdjacentHTML('beforeend', alertsTableHtml);

    document.getElementById('stBranch').addEventListener('change', async () => {
      const branchId = document.getElementById('stBranch').value;
      const whSelect = document.getElementById('stWarehouse');
      whSelect.innerHTML = '<option value="">جارٍ التحميل...</option>';
      whSelect.disabled = true;
      if (!branchId) {
        whSelect.innerHTML = '<option value="">— اختر الفرع أولاً —</option>';
        return;
      }
      try {
        const warehouses = await window.API.apiRequest(`/branches/${branchId}/warehouses`);
        if (!warehouses.length) {
          whSelect.innerHTML = '<option value="">لا توجد مخازن لهذا الفرع</option>';
          return;
        }
        whSelect.innerHTML = warehouses.map((w) => `<option value="${esc(w.id)}">${esc(w.name)}</option>`).join('');
        whSelect.disabled = false;
      } catch (err) {
        whSelect.innerHTML = `<option value="">تعذّر جلب المخازن</option>`;
      }
    });

    document.getElementById('stockEntrySaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('stockEntryMsg');
      const btn = document.getElementById('stockEntrySaveBtn');
      msg.textContent = '';
      msg.style.color = '';

      const warehouseId = document.getElementById('stWarehouse').value;
      const productId = document.getElementById('stProduct').value;
      const quantity = document.getElementById('stQuantity').value;

      if (!warehouseId || !productId) {
        msg.textContent = 'يجب اختيار الفرع والمخزن والصنف';
        msg.style.color = 'var(--danger)';
        return;
      }
      if (!quantity || Number(quantity) <= 0) {
        msg.textContent = 'الكمية يجب أن تكون أكبر من صفر';
        msg.style.color = 'var(--danger)';
        return;
      }
      if (!Number.isInteger(Number(quantity))) {
        msg.textContent = 'الكمية يجب أن تكون رقمًا صحيحًا بدون كسور';
        msg.style.color = 'var(--danger)';
        return;
      }

      btn.disabled = true;
      try {
        await window.API.apiRequest('/inventory/movements', {
          method: 'POST',
          body: {
            product_id: productId,
            warehouse_id: warehouseId,
            type: 'ADJUSTMENT_IN',
            quantity: Number(quantity),
          },
        });
        msg.textContent = 'تم إضافة الرصيد بنجاح';
        msg.style.color = 'var(--success)';
        setTimeout(() => pages.inventory(), 900);
      } catch (err) {
        msg.textContent = err.message || 'تعذّر إضافة الرصيد';
        msg.style.color = 'var(--danger)';
        btn.disabled = false;
      }
    });
  },

  async reports() {
    content.innerHTML = pageHeader('التقارير المالية', 'متاحة حصريًا للإدارة المركزية — تدعم فلترة بفرع أو عرض كل الفروع مجمّعة');
    const reports = [
      { key: 'trial-balance', title: 'ميزان المراجعة', desc: 'أرصدة جميع الحسابات مدين/دائن' },
      { key: 'income-statement', title: 'قائمة الدخل', desc: 'الأرباح والخسائر لفترة محدَّدة' },
      { key: 'balance-sheet', title: 'الميزانية العمومية', desc: 'الأصول والخصوم وحقوق الملكية كما بتاريخ محدَّد' },
      { key: 'aging', title: 'أعمار الديون', desc: 'مديونية العملاء والموردين موزَّعة حسب العمر' },
    ];
    content.innerHTML += `<div class="report-cards">` + reports.map((r) => `
      <div class="card report-card">
        <h3>${esc(r.title)}</h3>
        <p>${esc(r.desc)}</p>
        <button class="btn btn-primary" data-open-interactive="${esc(r.key)}">فتح العرض التفاعلي</button>
      </div>
    `).join('') + `</div>
    <div style="margin-top:16px;">
      <button class="btn btn-ghost" id="branchComparisonBtn">فتح مقارنة الفروع</button>
    </div>`;

    const INTERACTIVE_PAGE_BY_KEY = {
      'trial-balance': 'trialBalance',
      'income-statement': 'incomeStatement',
      'balance-sheet': 'balanceSheet',
      'aging': 'agingReport',
    };
    content.querySelectorAll('[data-open-interactive]').forEach((btn) => {
      btn.addEventListener('click', () => window.Router.navigateTo(INTERACTIVE_PAGE_BY_KEY[btn.dataset.openInteractive]));
    });
    document.getElementById('branchComparisonBtn').addEventListener('click', async () => {
      try {
        await window.API.apiRequest('/accounting/branch-comparison', { params: branchParam() });
        window.aldiqqa.shell.openExternal(window.API.getApiBase() + '/accounting/branch-comparison');
      } catch (err) {
        alert(err.message || 'تعذّر فتح التقرير');
      }
    });
  },

  async trialBalance() {
    let branchesList = [];
    try { branchesList = await window.API.apiRequest('/branches'); } catch (_) { branchesList = []; }

    content.innerHTML = pageHeader('ميزان المراجعة', 'رصيد افتتاحي + حركة الفترة + رصيد ختامي لكل حساب - إجمالي المدين والدائن لازم يتساويا', { page: 'reports', label: 'التقارير المالية' });

    content.insertAdjacentHTML('beforeend', `
      <div style="display:grid;grid-template-columns:repeat(auto-fit, minmax(160px, 1fr));gap:10px;margin-bottom:16px;align-items:end;">
        <div class="field">
          <label>من تاريخ (اختياري)</label>
          <input type="date" id="tbDateFrom" />
        </div>
        <div class="field">
          <label>إلى تاريخ (اختياري)</label>
          <input type="date" id="tbDateTo" />
        </div>
        <div class="field">
          <label>الفرع</label>
          <select id="tbBranch">
            <option value="">كل الفروع (موحّد)</option>
            ${branchesList.map((b) => `<option value="${esc(b.id)}">${esc(b.name)}</option>`).join('')}
          </select>
        </div>
        <button type="button" class="btn btn-primary" id="tbApplyBtn" style="height:42px;">تطبيق</button>
        <button type="button" class="btn btn-ghost" id="tbPdfBtn" style="height:42px;">تنزيل PDF</button>
      </div>
      <div id="tbSummary"></div>
      <div id="tbTableWrap"></div>
    `);

    async function loadTrialBalance() {
      const wrap = document.getElementById('tbTableWrap');
      const summary = document.getElementById('tbSummary');
      wrap.innerHTML = `<div class="loading-row" style="color:var(--text-muted);font-size:14.5px;">جارٍ التحميل...</div>`;
      const dateFrom = document.getElementById('tbDateFrom').value;
      const dateTo = document.getElementById('tbDateTo').value;
      const branchId = document.getElementById('tbBranch').value;
      const params = {};
      if (dateFrom) params.date_from = dateFrom;
      if (dateTo) params.date_to = dateTo;
      if (branchId) params.branch_id = branchId;

      try {
        const data = await window.API.apiRequest('/reports/trial-balance', { params });
        const rows = data.rows.map((r) => `
          <tr class="ledger-row" data-account-id="${esc(r.id)}" style="cursor:pointer;" title="اضغط لفتح دفتر الأستاذ لهذا الحساب">
            <td>${esc(r.code)}</td>
            <td>${esc(r.name)}</td>
            <td class="num">${Number(r.opening_debit) > 0 ? fmtMoney(r.opening_debit) : '—'}</td>
            <td class="num">${Number(r.opening_credit) > 0 ? fmtMoney(r.opening_credit) : '—'}</td>
            <td class="num">${Number(r.period_debit) > 0 ? fmtMoney(r.period_debit) : '—'}</td>
            <td class="num">${Number(r.period_credit) > 0 ? fmtMoney(r.period_credit) : '—'}</td>
            <td class="num" style="font-weight:700;">${Number(r.debit) > 0 ? fmtMoney(r.debit) : '—'}</td>
            <td class="num" style="font-weight:700;">${Number(r.credit) > 0 ? fmtMoney(r.credit) : '—'}</td>
          </tr>
        `).join('');
        wrap.innerHTML = `
          <div class="table-wrap"><table class="data-table">
            <thead><tr>
              <th>الرمز</th><th>اسم الحساب</th>
              <th>افتتاحي مدين</th><th>افتتاحي دائن</th>
              <th>حركة مدين</th><th>حركة دائن</th>
              <th>ختامي مدين</th><th>ختامي دائن</th>
            </tr></thead>
            <tbody>${rows || '<tr><td colspan="8" class="loading-row">لا توجد حركات مطابقة</td></tr>'}</tbody>
            <tfoot><tr style="font-weight:800;border-top:2px solid var(--border);">
              <td colspan="6">الإجمالي</td>
              <td class="num">${fmtMoney(data.total_debit)}</td>
              <td class="num">${fmtMoney(data.total_credit)}</td>
            </tr></tfoot>
          </table></div>
        `;
        summary.innerHTML = `
          <div class="card" style="padding:14px 18px;margin-bottom:14px;display:inline-block;">
            ${data.is_balanced
              ? `<span style="color:var(--success);font-weight:700;">✓ الميزان متوازن (المدين = الدائن)</span>`
              : `<span style="color:var(--danger);font-weight:700;">⚠ الميزان غير متوازن - يوجد اختلاف محاسبي يجب مراجعته</span>`}
          </div>
        `;
        // اضغط أي صف حساب لفتح دفتر أستاذه - نفس فلاتر الفرع/الفترة الحالية تنتقل معه
        wrap.querySelectorAll('.ledger-row').forEach((row) => {
          row.addEventListener('click', () => {
            pendingLedgerAccountId = row.dataset.accountId;
            pendingLedgerFilters = { dateFrom, dateTo, branchId };
            window.Router.navigateTo('generalLedger');
          });
        });
      } catch (err) {
        wrap.innerHTML = `<div style="color:var(--danger);font-size:14.5px;">تعذّر جلب ميزان المراجعة</div>`;
      }
    }

    document.getElementById('tbApplyBtn').addEventListener('click', loadTrialBalance);
    document.getElementById('tbPdfBtn').addEventListener('click', async () => {
      const dateFrom = document.getElementById('tbDateFrom').value;
      const dateTo = document.getElementById('tbDateTo').value;
      const branchId = document.getElementById('tbBranch').value;
      const params = new URLSearchParams();
      if (dateFrom) params.set('date_from', dateFrom);
      if (dateTo) params.set('date_to', dateTo);
      if (branchId) params.set('branch_id', branchId);
      const qs = params.toString();
      const url = `${window.API.getApiBase()}/reports/trial-balance/pdf${qs ? '?' + qs : ''}`;
      await window.aldiqqa.shell.openExternal(url);
    });

    loadTrialBalance();
  },

  async incomeStatement() {
    let branchesList = [];
    try { branchesList = await window.API.apiRequest('/branches'); } catch (_) { branchesList = []; }

    content.innerHTML = pageHeader('قائمة الدخل', 'الإيرادات - تكلفة البضاعة المباعة = مجمل الربح، ثم - المصروفات التشغيلية = صافي الربح، لفترة محدَّدة', { page: 'reports', label: 'التقارير المالية' });

    content.insertAdjacentHTML('beforeend', `
      <div style="display:grid;grid-template-columns:repeat(auto-fit, minmax(160px, 1fr));gap:10px;margin-bottom:16px;align-items:end;">
        <div class="field">
          <label>من تاريخ (اختياري)</label>
          <input type="date" id="isDateFrom" />
        </div>
        <div class="field">
          <label>إلى تاريخ (اختياري)</label>
          <input type="date" id="isDateTo" />
        </div>
        <div class="field">
          <label>الفرع</label>
          <select id="isBranch">
            <option value="">كل الفروع (موحّد)</option>
            ${branchesList.map((b) => `<option value="${esc(b.id)}">${esc(b.name)}</option>`).join('')}
          </select>
        </div>
        <button type="button" class="btn btn-primary" id="isApplyBtn" style="height:42px;">تطبيق</button>
        <button type="button" class="btn btn-ghost" id="isPdfBtn" style="height:42px;">تنزيل PDF</button>
      </div>
      <div id="isTableWrap"></div>
    `);

    function amountRows(items) {
      return items.map((r) => `<tr><td>${esc(r.code)}</td><td>${esc(r.name)}</td><td class="num">${fmtMoney(r.amount)}</td></tr>`).join('');
    }

    async function loadIncomeStatement() {
      const wrap = document.getElementById('isTableWrap');
      wrap.innerHTML = `<div class="loading-row" style="color:var(--text-muted);font-size:14.5px;">جارٍ التحميل...</div>`;
      const params = {};
      const dateFrom = document.getElementById('isDateFrom').value;
      const dateTo = document.getElementById('isDateTo').value;
      const branchId = document.getElementById('isBranch').value;
      if (dateFrom) params.date_from = dateFrom;
      if (dateTo) params.date_to = dateTo;
      if (branchId) params.branch_id = branchId;

      try {
        const data = await window.API.apiRequest('/reports/income-statement', { params });
        wrap.innerHTML = `
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>الرمز</th><th>الحساب</th><th>المبلغ</th></tr></thead>
            <tbody>
              <tr style="background:var(--surface-2);"><td colspan="3" style="font-weight:700;">الإيرادات</td></tr>
              ${amountRows(data.revenues) || '<tr><td colspan="3" class="loading-row">لا توجد إيرادات ضمن الفترة</td></tr>'}
              <tr style="font-weight:700;border-top:1px solid var(--border);"><td colspan="2">إجمالي الإيرادات</td><td class="num">${fmtMoney(data.total_revenue)}</td></tr>
              <tr style="background:var(--surface-2);"><td colspan="3" style="font-weight:700;">تكلفة البضاعة المباعة</td></tr>
              ${amountRows(data.cogs) || '<tr><td colspan="3" class="loading-row">لا توجد</td></tr>'}
              <tr style="font-weight:700;border-top:1px solid var(--border);"><td colspan="2">مجمل الربح</td><td class="num" style="color:${Number(data.gross_profit) >= 0 ? 'var(--success)' : 'var(--danger)'};">${fmtMoney(data.gross_profit)}</td></tr>
              <tr style="background:var(--surface-2);"><td colspan="3" style="font-weight:700;">المصروفات التشغيلية</td></tr>
              ${amountRows(data.expenses) || '<tr><td colspan="3" class="loading-row">لا توجد</td></tr>'}
            </tbody>
            <tfoot><tr style="font-weight:800;border-top:2px solid var(--border);">
              <td colspan="2">صافي الربح</td>
              <td class="num" style="color:${Number(data.net_profit) >= 0 ? 'var(--success)' : 'var(--danger)'};font-size:16px;">${fmtMoney(data.net_profit)}</td>
            </tr></tfoot>
          </table></div>
        `;
      } catch (err) {
        wrap.innerHTML = `<div style="color:var(--danger);font-size:14.5px;">تعذّر جلب قائمة الدخل</div>`;
      }
    }

    document.getElementById('isApplyBtn').addEventListener('click', loadIncomeStatement);
    document.getElementById('isPdfBtn').addEventListener('click', async () => {
      const params = new URLSearchParams();
      const dateFrom = document.getElementById('isDateFrom').value;
      const dateTo = document.getElementById('isDateTo').value;
      const branchId = document.getElementById('isBranch').value;
      if (dateFrom) params.set('date_from', dateFrom);
      if (dateTo) params.set('date_to', dateTo);
      if (branchId) params.set('branch_id', branchId);
      const qs = params.toString();
      await window.aldiqqa.shell.openExternal(`${window.API.getApiBase()}/reports/income-statement/pdf${qs ? '?' + qs : ''}`);
    });

    loadIncomeStatement();
  },

  async balanceSheet() {
    let branchesList = [];
    try { branchesList = await window.API.apiRequest('/branches'); } catch (_) { branchesList = []; }

    content.innerHTML = pageHeader('الميزانية العمومية', 'الأصول = الخصوم + حقوق الملكية، كما بتاريخ محدَّد (لقطة تراكمية من بداية النظام حتى ذاك التاريخ)', { page: 'reports', label: 'التقارير المالية' });

    content.insertAdjacentHTML('beforeend', `
      <div style="display:grid;grid-template-columns:repeat(auto-fit, minmax(160px, 1fr));gap:10px;margin-bottom:16px;align-items:end;">
        <div class="field">
          <label>كما بتاريخ (اختياري - افتراضيًا الآن)</label>
          <input type="date" id="bsDateTo" />
        </div>
        <div class="field">
          <label>الفرع</label>
          <select id="bsBranch">
            <option value="">كل الفروع (موحّد)</option>
            ${branchesList.map((b) => `<option value="${esc(b.id)}">${esc(b.name)}</option>`).join('')}
          </select>
        </div>
        <button type="button" class="btn btn-primary" id="bsApplyBtn" style="height:42px;">تطبيق</button>
        <button type="button" class="btn btn-ghost" id="bsPdfBtn" style="height:42px;">تنزيل PDF</button>
      </div>
      <div id="bsSummary"></div>
      <div id="bsTableWrap"></div>
    `);

    function amountRows(items) {
      return items.map((r) => `<tr><td>${esc(r.code)}</td><td>${esc(r.name)}</td><td class="num">${fmtMoney(r.amount)}</td></tr>`).join('');
    }

    async function loadBalanceSheet() {
      const wrap = document.getElementById('bsTableWrap');
      const summary = document.getElementById('bsSummary');
      wrap.innerHTML = `<div class="loading-row" style="color:var(--text-muted);font-size:14.5px;">جارٍ التحميل...</div>`;
      const params = {};
      const dateTo = document.getElementById('bsDateTo').value;
      const branchId = document.getElementById('bsBranch').value;
      if (dateTo) params.date_to = dateTo;
      if (branchId) params.branch_id = branchId;

      try {
        const data = await window.API.apiRequest('/reports/balance-sheet', { params });
        wrap.innerHTML = `
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:20px;">
            <div class="table-wrap"><table class="data-table">
              <thead><tr><th colspan="3">الأصول</th></tr><tr><th>الرمز</th><th>الحساب</th><th>المبلغ</th></tr></thead>
              <tbody>${amountRows(data.assets) || '<tr><td colspan="3" class="loading-row">لا توجد</td></tr>'}</tbody>
              <tfoot><tr style="font-weight:800;border-top:2px solid var(--border);"><td colspan="2">إجمالي الأصول</td><td class="num">${fmtMoney(data.total_assets)}</td></tr></tfoot>
            </table></div>
            <div>
              <div class="table-wrap" style="margin-bottom:16px;"><table class="data-table">
                <thead><tr><th colspan="3">الخصوم</th></tr><tr><th>الرمز</th><th>الحساب</th><th>المبلغ</th></tr></thead>
                <tbody>${amountRows(data.liabilities) || '<tr><td colspan="3" class="loading-row">لا توجد</td></tr>'}</tbody>
                <tfoot><tr style="font-weight:700;border-top:1px solid var(--border);"><td colspan="2">إجمالي الخصوم</td><td class="num">${fmtMoney(data.total_liabilities)}</td></tr></tfoot>
              </table></div>
              <div class="table-wrap"><table class="data-table">
                <thead><tr><th colspan="3">حقوق الملكية</th></tr><tr><th>الرمز</th><th>الحساب</th><th>المبلغ</th></tr></thead>
                <tbody>${amountRows(data.equity) || '<tr><td colspan="3" class="loading-row">لا توجد</td></tr>'}</tbody>
                <tfoot><tr style="font-weight:800;border-top:2px solid var(--border);"><td colspan="2">إجمالي الخصوم وحقوق الملكية</td><td class="num">${fmtMoney(Number(data.total_liabilities) + Number(data.total_equity))}</td></tr></tfoot>
              </table></div>
            </div>
          </div>
        `;
        summary.innerHTML = `
          <div class="card" style="padding:14px 18px;margin-bottom:14px;display:inline-block;">
            ${data.is_balanced
              ? `<span style="color:var(--success);font-weight:700;">✓ الميزانية متوازنة (الأصول = الخصوم + حقوق الملكية)</span>`
              : `<span style="color:var(--danger);font-weight:700;">⚠ الميزانية غير متوازنة - يوجد اختلاف محاسبي يجب مراجعته</span>`}
          </div>
        `;
      } catch (err) {
        wrap.innerHTML = `<div style="color:var(--danger);font-size:14.5px;">تعذّر جلب الميزانية العمومية</div>`;
      }
    }

    document.getElementById('bsApplyBtn').addEventListener('click', loadBalanceSheet);
    document.getElementById('bsPdfBtn').addEventListener('click', async () => {
      const params = new URLSearchParams();
      const dateTo = document.getElementById('bsDateTo').value;
      const branchId = document.getElementById('bsBranch').value;
      if (dateTo) params.set('date_to', dateTo);
      if (branchId) params.set('branch_id', branchId);
      const qs = params.toString();
      await window.aldiqqa.shell.openExternal(`${window.API.getApiBase()}/reports/balance-sheet/pdf${qs ? '?' + qs : ''}`);
    });

    loadBalanceSheet();
  },

  async agingReport() {
    content.innerHTML = pageHeader('أعمار الديون', 'مديونية العملاء (نستحق منهم) والموردين (نستحق لهم) موزَّعة حسب عدد أيام الاستحقاق', { page: 'reports', label: 'التقارير المالية' });

    content.insertAdjacentHTML('beforeend', `
      <div style="display:flex;gap:10px;margin-bottom:16px;">
        <button type="button" class="btn btn-primary" id="agingArBtn">ديون العملاء (AR)</button>
        <button type="button" class="btn btn-ghost" id="agingApBtn">ذمم الموردين (AP)</button>
      </div>
      <div id="agingContent"></div>
    `);

    const BUCKET_LABELS = { '0-30': '٠-٣٠ يوم', '31-60': '٣١-٦٠ يوم', '61-90': '٦١-٩٠ يوم', '90+': 'أكثر من ٩٠ يوم' };

    async function loadAging(type) {
      const wrap = document.getElementById('agingContent');
      wrap.innerHTML = `<div class="loading-row" style="color:var(--text-muted);font-size:14.5px;">جارٍ التحميل...</div>`;
      try {
        const data = await window.API.apiRequest(`/reports/${type}-aging`, { params: branchParam() });
        const bucketsCardsHtml = Object.entries(data.buckets).map(([k, v]) => `
          <div class="card" style="padding:14px 16px;">
            <div style="font-size:12px;color:var(--text-muted);margin-bottom:4px;">${esc(BUCKET_LABELS[k])}</div>
            <div class="num" style="font-size:17px;font-weight:800;">${fmtMoney(v)}</div>
          </div>
        `).join('');
        const approximateNote = type === 'ap'
          ? `<div class="note-box" style="margin-bottom:14px;">تقريبي: أوامر الشراء لا تحمل مبلغًا مدفوعًا خاصًا بها (الدفعات تُخصَم من رصيد المورّد الكلي مباشرة) - توزيع البنود بين الأعمار تقديري، لكن الإجمالي (${fmtMoney(data.total_actual_balance)}) مطابق للرصيد الفعلي.</div>`
          : '';
        const rows = data.rows.map((r) => type === 'ar'
          ? `<tr><td>${esc(r.invoice_number)}</td><td>${fmtDate(r.issue_date)}</td><td>${r.age_days} يوم</td><td>${esc(BUCKET_LABELS[r.bucket])}</td><td class="num" style="font-weight:600;">${fmtMoney(r.remaining)}</td></tr>`
          : `<tr><td>${esc(r.po_number)}</td><td>${fmtDate(r.order_date)}</td><td>${r.age_days} يوم</td><td>${esc(BUCKET_LABELS[r.bucket])}</td><td class="num" style="font-weight:600;">${fmtMoney(r.amount)}</td></tr>`
        ).join('');
        wrap.innerHTML = `
          <div style="display:grid;grid-template-columns:repeat(auto-fit, minmax(140px, 1fr));gap:12px;margin-bottom:16px;">${bucketsCardsHtml}</div>
          ${approximateNote}
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>${type === 'ar' ? 'رقم الفاتورة' : 'رقم أمر الشراء'}</th><th>التاريخ</th><th>العمر</th><th>الفئة</th><th>المبلغ</th></tr></thead>
            <tbody>${rows || '<tr><td colspan="5" class="loading-row">لا توجد ديون مستحقة حاليًا 🎉</td></tr>'}</tbody>
          </table></div>
        `;
      } catch (err) {
        wrap.innerHTML = `<div style="color:var(--danger);font-size:14.5px;">تعذّر جلب التقرير</div>`;
      }
    }

    document.getElementById('agingArBtn').addEventListener('click', (e) => {
      e.target.className = 'btn btn-primary';
      document.getElementById('agingApBtn').className = 'btn btn-ghost';
      loadAging('ar');
    });
    document.getElementById('agingApBtn').addEventListener('click', (e) => {
      e.target.className = 'btn btn-primary';
      document.getElementById('agingArBtn').className = 'btn btn-ghost';
      loadAging('ap');
    });
    loadAging('ar');
  },

  async generalLedger() {
    let branchesList = [];
    try { branchesList = await window.API.apiRequest('/branches'); } catch (_) { branchesList = []; }

    if (!pendingLedgerAccountId) {
      content.innerHTML = pageHeader('دفتر الأستاذ', '...', { page: 'trialBalance', label: 'ميزان المراجعة' });
      content.insertAdjacentHTML('beforeend', noteBox('افتح دفتر الأستاذ من ميزان المراجعة - اضغط أي حساب هناك.'));
      return;
    }
    const accountId = pendingLedgerAccountId;
    const carriedFilters = pendingLedgerFilters || {};
    pendingLedgerAccountId = '';
    pendingLedgerFilters = {};

    content.innerHTML = pageHeader('دفتر الأستاذ', 'رصيد سابق + كل حركات الحساب بترتيب زمني برصيد جارٍ - اضغط أي سطر لفتح القيد الأصلي', { page: 'trialBalance', label: 'ميزان المراجعة' });

    content.insertAdjacentHTML('beforeend', `
      <div style="display:grid;grid-template-columns:repeat(auto-fit, minmax(160px, 1fr));gap:10px;margin-bottom:16px;align-items:end;">
        <div class="field">
          <label>من تاريخ (اختياري)</label>
          <input type="date" id="glDateFrom" value="${esc(carriedFilters.dateFrom || '')}" />
        </div>
        <div class="field">
          <label>إلى تاريخ (اختياري)</label>
          <input type="date" id="glDateTo" value="${esc(carriedFilters.dateTo || '')}" />
        </div>
        <div class="field">
          <label>الفرع</label>
          <select id="glBranch">
            <option value="">كل الفروع (موحّد)</option>
            ${branchesList.map((b) => `<option value="${esc(b.id)}" ${b.id === carriedFilters.branchId ? 'selected' : ''}>${esc(b.name)}</option>`).join('')}
          </select>
        </div>
        <button type="button" class="btn btn-primary" id="glApplyBtn" style="height:42px;">تطبيق</button>
      </div>
      <div id="glHeader"></div>
      <div id="glTableWrap"></div>
    `);

    async function loadLedger() {
      const wrap = document.getElementById('glTableWrap');
      const header = document.getElementById('glHeader');
      wrap.innerHTML = `<div class="loading-row" style="color:var(--text-muted);font-size:14.5px;">جارٍ التحميل...</div>`;
      const dateFrom = document.getElementById('glDateFrom').value;
      const dateTo = document.getElementById('glDateTo').value;
      const branchId = document.getElementById('glBranch').value;
      const params = {};
      if (dateFrom) params.date_from = dateFrom;
      if (dateTo) params.date_to = dateTo;
      if (branchId) params.branch_id = branchId;

      try {
        const data = await window.API.apiRequest(`/reports/general-ledger/${accountId}`, { params });
        header.innerHTML = `
          <div class="card" style="padding:16px 20px;margin-bottom:16px;">
            <div style="font-size:17px;font-weight:700;margin-bottom:4px;">${esc(data.account_code)} — ${esc(data.account_name)}</div>
            <div style="font-size:14.5px;color:var(--text-muted);">الرصيد السابق: <span class="num" style="font-weight:600;color:var(--text);">${fmtMoney(data.opening_balance)}</span></div>
          </div>
        `;
        const rows = data.rows.map((r) => `
          <tr class="ledger-entry-row" data-journal-entry-id="${esc(r.journal_entry_id)}" style="cursor:pointer;">
            <td>${fmtDate(r.date)}</td>
            <td>${esc(r.memo || '—')}</td>
            <td class="num">${Number(r.debit) > 0 ? fmtMoney(r.debit) : '—'}</td>
            <td class="num">${Number(r.credit) > 0 ? fmtMoney(r.credit) : '—'}</td>
            <td class="num" style="font-weight:700;">${fmtMoney(r.running_balance)}</td>
          </tr>
        `).join('');
        wrap.innerHTML = `
          <div class="table-wrap"><table class="data-table">
            <thead><tr><th>التاريخ</th><th>البيان</th><th>مدين</th><th>دائن</th><th>الرصيد الجاري</th></tr></thead>
            <tbody>${rows || '<tr><td colspan="5" class="loading-row">لا توجد حركات ضمن هذه الفترة</td></tr>'}</tbody>
            <tfoot><tr style="font-weight:800;border-top:2px solid var(--border);">
              <td colspan="2">الإجمالي</td>
              <td class="num">${fmtMoney(data.total_debit)}</td>
              <td class="num">${fmtMoney(data.total_credit)}</td>
              <td class="num">${fmtMoney(data.closing_balance)}</td>
            </tr></tfoot>
          </table></div>
        `;
        // اضغط أي سطر حركة لفتح القيد الأصلي الكامل (كل أطرافه، مو بس هذا الحساب)
        wrap.querySelectorAll('.ledger-entry-row').forEach((row) => {
          row.addEventListener('click', async () => {
            try {
              const entry = await window.API.apiRequest(`/accounting/journal-entries/${row.dataset.journalEntryId}`);
              const linesHtml = entry.lines.map((l) => `
                <tr>
                  <td>${esc(l.account_code)} — ${esc(l.account_name)}</td>
                  <td class="num">${Number(l.debit) > 0 ? fmtMoney(l.debit) : '—'}</td>
                  <td class="num">${Number(l.credit) > 0 ? fmtMoney(l.credit) : '—'}</td>
                </tr>
              `).join('');
              showDetailModal(`القيد - ${fmtDate(entry.date)}`, `
                <div style="font-size:14.5px;color:var(--text-muted);margin-bottom:12px;">${esc(entry.memo || '—')}</div>
                <div class="table-wrap"><table class="data-table">
                  <thead><tr><th>الحساب</th><th>مدين</th><th>دائن</th></tr></thead>
                  <tbody>${linesHtml}</tbody>
                </table></div>
              `);
            } catch (_) {
              alert('تعذّر جلب تفاصيل القيد');
            }
          });
        });
      } catch (err) {
        wrap.innerHTML = `<div style="color:var(--danger);font-size:14.5px;">تعذّر جلب دفتر الأستاذ</div>`;
      }
    }

    document.getElementById('glApplyBtn').addEventListener('click', loadLedger);
    loadLedger();
  },

  async notifications() {
    content.innerHTML = pageHeader('الإشعارات', 'إشعاراتك الشخصية + إشعارات فرعك العامة (مخزون منخفض، تحويلات، استلام مشتريات)');
    content.innerHTML += await renderTable({
      endpoint: '/notifications',
      params: {},
      emptyText: 'لا توجد إشعارات',
      columns: [
        { label: 'العنوان', key: 'title' },
        { label: 'التفاصيل', key: 'body' },
        { label: 'النوع', key: 'type' },
        { label: 'التاريخ', render: (r) => fmtDate(r.created_at) },
        { label: 'مقروء', render: (r) => (r.is_read === 'true' ? 'نعم' : 'لا') },
      ],
    });
  },

  async audit() {
    content.innerHTML = pageHeader('سجل التدقيق', 'سجل كامل بدون إمكانية حذف: من نفّذ العملية، متى، ومن أي IP');
    content.innerHTML += await renderTable({
      endpoint: '/audit-log',
      params: branchParam(),
      emptyText: 'لا توجد سجلات',
      enrich: async () => { await getUsersMap(); },
      columns: [
        { label: 'التاريخ', render: (r) => fmtDate(r.created_at) },
        { label: 'المستخدم', render: (r) => esc((nameCache.users || {})[r.actor_id] || '—') },
        { label: 'العملية', key: 'action' },
        { label: 'نوع الكيان', key: 'entity_type' },
        { label: 'IP', key: 'ip_address' },
      ],
    });
  },

  async approvals() {
    content.innerHTML = pageHeader('طلبات الموافقة', 'خصومات الفواتير التي تتجاوز 10% تتطلب اعتماد مدير فرع أو إدارة مركزية');
    content.innerHTML += await renderTable({
      endpoint: '/approvals',
      params: { status: 'PENDING', ...branchParam() },
      emptyText: 'لا توجد طلبات معلّقة',
      enrich: async () => { await getUsersMap(); },
      columns: [
        { label: 'النوع', key: 'kind' },
        { label: 'مقدّم الطلب', render: (r) => esc((nameCache.users || {})[r.requested_by_id] || r.requested_by_id) },
        { label: 'المبلغ', render: (r) => `<span class="num">${fmtMoney(r.amount)}</span>` },
        { label: 'التاريخ', render: (r) => fmtDate(r.created_at) },
        { label: 'الحالة', render: (r) => badge(r.status) },
      ],
    });
  },

  async products() {
    content.innerHTML = pageHeader('المنتجات', 'أساس الإدخال المخزني والفواتير - يعتمد على التصنيف');

    let categoriesList = [];
    let unitsList = [];
    try {
      categoriesList = await window.API.apiRequest('/categories');
    } catch (_) {
      categoriesList = [];
    }
    try {
      unitsList = await window.API.apiRequest('/units');
    } catch (_) {
      unitsList = [];
    }

    // نبني خيارات التصنيف بترتيب هرمي بسيط: رئيسي، ثم فرعياته بمسافة بادئة
    const parents = categoriesList.filter((c) => !c.parent_id);
    const categoryOptions = [];
    for (const parent of parents) {
      categoryOptions.push([parent.id, parent.name]);
      categoriesList
        .filter((c) => c.parent_id === parent.id)
        .forEach((child) => categoryOptions.push([child.id, '— ' + child.name]));
    }

    const productsTableHtml = await renderTable({
      endpoint: '/products',
      params: {},
      emptyText: 'لا توجد منتجات بعد',
      columns: [
        { label: 'الاسم', key: 'name' },
        { label: 'الكود (SKU)', key: 'sku' },
        { label: 'سعر البيع', render: (r) => `<span class="num">${fmtMoney(r.sell_price)}</span>` },
        { label: 'الضريبة %', render: (r) => `<span class="num">${fmtMoney(r.tax_rate)}</span>` },
        { label: 'مفعّل', render: (r) => (r.is_active ? 'نعم' : 'لا') },
      ],
    });

    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;max-width:520px;margin-bottom:20px;">
        <h3 style="margin:0 0 16px;font-size:17px;">إضافة منتج جديد</h3>
        <div style="display:flex;flex-direction:column;gap:14px;">
          <div class="field">
            <label>اسم المنتج</label>
            <input type="text" id="pFullName" />
          </div>
          <div class="field">
            <label>الكود (SKU) - فريد لكل منتج</label>
            <input type="text" id="pSku" />
          </div>
          <div class="field">
            <label>التصنيف</label>
            <select id="pCategory">
              <option value="">— بدون تصنيف —</option>
              ${categoryOptions.map(([id, name]) => `<option value="${esc(id)}">${esc(name)}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>الوحدة</label>
            <select id="pUnit">
              <option value="">— بدون وحدة —</option>
              ${unitsList.map((u) => `<option value="${esc(u.id)}">${esc(u.name)}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>سعر البيع (دينار)</label>
            <input type="number" id="pSellPrice" min="0" step="1" />
          </div>
          <div class="field">
            <label>سعر التكلفة (دينار)</label>
            <input type="number" id="pCostPrice" min="0" step="1" />
          </div>
          <div id="newProductMsg" style="font-size:14.5px;"></div>
          <button type="button" class="btn btn-primary" id="newProductSaveBtn">إنشاء المنتج</button>
        </div>
      </div>
    `);

    content.insertAdjacentHTML('beforeend', productsTableHtml);

    document.getElementById('newProductSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('newProductMsg');
      const btn = document.getElementById('newProductSaveBtn');
      msg.textContent = '';
      msg.style.color = '';

      const name = document.getElementById('pFullName').value.trim();
      const sku = document.getElementById('pSku').value.trim();
      const sellPrice = document.getElementById('pSellPrice').value;
      const costPrice = document.getElementById('pCostPrice').value;

      if (!name || !sku) {
        msg.textContent = 'اسم المنتج والكود (SKU) مطلوبان';
        msg.style.color = 'var(--danger)';
        return;
      }
      if (sellPrice === '' || costPrice === '') {
        msg.textContent = 'سعر البيع وسعر التكلفة مطلوبان';
        msg.style.color = 'var(--danger)';
        return;
      }
      if (!Number.isInteger(Number(sellPrice)) || !Number.isInteger(Number(costPrice))) {
        msg.textContent = 'سعر البيع وسعر التكلفة يجب أن يكونا أرقامًا صحيحة بدون كسور';
        msg.style.color = 'var(--danger)';
        return;
      }

      btn.disabled = true;
      try {
        await window.API.apiRequest('/products', {
          method: 'POST',
          body: {
            name,
            sku,
            category_id: document.getElementById('pCategory').value || null,
            unit_id: document.getElementById('pUnit').value || null,
            sell_price: Number(sellPrice),
            cost_price: Number(costPrice),
          },
        });
        msg.textContent = 'تم إنشاء المنتج بنجاح';
        msg.style.color = 'var(--success)';
        setTimeout(() => pages.products(), 700);
      } catch (err) {
        msg.textContent = err.message || 'تعذّر إنشاء المنتج';
        msg.style.color = 'var(--danger)';
        btn.disabled = false;
      }
    });
  },

  async warehouses() {
    content.innerHTML = pageHeader('المخازن', 'قائمة الفروع ومخازن كل فرع');

    // خطوة 1: جلب الفروع المسموح للمستخدم رؤيتها
    let branches;
    try {
      branches = await window.API.apiRequest('/branches');
    } catch (err) {
      content.innerHTML += noteBox('تعذّر جلب قائمة الفروع: ' + (err.message || 'خطأ غير معروف'));
      return;
    }

    if (!branches || !branches.length) {
      content.innerHTML += noteBox('لا توجد فروع ظاهرة لحسابك. تأكد أن حسابك مربوط بفرع، أو راجع الإدارة.');
      return;
    }

    // حاوية لكل فرع - تُملأ بمخازنه بشكل مستقل، بحيث فشل فرع واحد لا يوقف عرض البقية
    content.innerHTML += branches.map((b) => `
      <div class="card" style="padding:16px 20px;margin-bottom:14px;">
        <h3 style="margin:0 0 10px;font-size:17px;">${esc(b.name)} <span style="color:var(--text-muted);font-size:13.5px;">(${esc(b.code)})</span></h3>
        <div id="wh-${esc(b.id)}" style="font-size:14.5px;color:var(--text-muted);">جارٍ تحميل المخازن...</div>
      </div>
    `).join('');

    // خطوة 2: لكل فرع، جلب مخازنه بشكل منفصل ومستقل
    for (const b of branches) {
      const box = document.getElementById(`wh-${b.id}`);
      try {
        const warehouses = await window.API.apiRequest(`/branches/${b.id}/warehouses`);
        if (!warehouses || !warehouses.length) {
          box.textContent = 'لا توجد مخازن مسجّلة لهذا الفرع';
          continue;
        }
        box.innerHTML = `<table class="data-table"><thead><tr>
            <th>اسم المخزن</th><th>افتراضي</th><th>مفعّل</th>
          </tr></thead><tbody>${warehouses.map((w) => `
            <tr>
              <td>${esc(w.name)}</td>
              <td>${w.is_default ? 'نعم' : 'لا'}</td>
              <td>${w.is_active ? 'نعم' : 'لا'}</td>
            </tr>`).join('')}</tbody></table>`;
      } catch (err) {
        box.innerHTML = `<span style="color:var(--danger);">تعذّر جلب مخازن هذا الفرع: ${esc(err.message || 'خطأ غير معروف')}</span>`;
      }
    }
  },

  async profile() {
    let me;
    try {
      me = await window.API.apiRequest('/users/me');
    } catch (err) {
      content.innerHTML = pageHeader('حسابي', '') + noteBox(err.message || 'تعذّر جلب بيانات حسابك');
      return;
    }

    content.innerHTML = pageHeader('حسابي', 'تعديل بياناتك الأساسية أو تغيير كلمة المرور') + `
      <div class="card" style="padding:20px;max-width:480px;margin-bottom:20px;">
        <h3 style="margin:0 0 16px;font-size:17px;">البيانات الأساسية</h3>
        <div style="display:flex;flex-direction:column;gap:14px;">
          <div class="field">
            <label>الاسم الكامل</label>
            <input type="text" id="pfFullName" value="${esc(me.full_name || '')}" />
          </div>
          <div class="field">
            <label>البريد الإلكتروني</label>
            <input type="email" id="pfEmail" value="${esc(me.email || '')}" />
          </div>
          <div class="field">
            <label>رقم الهاتف</label>
            <input type="text" id="pfPhone" value="${esc(me.phone || '')}" />
          </div>
          <div id="profileMsg" style="font-size:14.5px;"></div>
          <button type="button" class="btn btn-primary" id="profileSaveBtn">حفظ التغييرات</button>
        </div>
      </div>

      <div class="card" style="padding:20px;max-width:480px;">
        <h3 style="margin:0 0 16px;font-size:17px;">تغيير كلمة المرور</h3>
        <div style="display:flex;flex-direction:column;gap:14px;">
          <div class="field">
            <label>كلمة المرور الحالية</label>
            <input type="password" id="pfCurrentPassword" />
          </div>
          <div class="field">
            <label>كلمة المرور الجديدة (6 أحرف على الأقل)</label>
            <input type="password" id="pfNewPassword" minlength="6" />
          </div>
          <div class="field">
            <label>تأكيد كلمة المرور الجديدة</label>
            <input type="password" id="pfConfirmPassword" minlength="6" />
          </div>
          <div id="passwordMsg" style="font-size:14.5px;"></div>
          <button type="button" class="btn btn-primary" id="passwordSaveBtn">تغيير كلمة المرور</button>
        </div>
      </div>
    `;

    document.getElementById('profileSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('profileMsg');
      const btn = document.getElementById('profileSaveBtn');
      msg.textContent = '';
      msg.style.color = '';

      const fullName = document.getElementById('pfFullName').value.trim();
      if (!fullName) {
        msg.textContent = 'الاسم الكامل مطلوب';
        msg.style.color = 'var(--danger)';
        return;
      }

      btn.disabled = true;
      try {
        await window.API.apiRequest('/users/me', {
          method: 'PATCH',
          body: {
            full_name: fullName,
            email: document.getElementById('pfEmail').value.trim() || null,
            phone: document.getElementById('pfPhone').value.trim() || null,
          },
        });
        msg.textContent = 'تم حفظ التغييرات بنجاح';
        msg.style.color = 'var(--success)';
        const label = document.getElementById('userLabel');
        if (label) label.textContent = fullName;
      } catch (err) {
        msg.textContent = err.message || 'تعذّر حفظ التغييرات';
        msg.style.color = 'var(--danger)';
      } finally {
        btn.disabled = false;
      }
    });

    document.getElementById('passwordSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('passwordMsg');
      const btn = document.getElementById('passwordSaveBtn');
      msg.textContent = '';
      msg.style.color = '';

      const currentPassword = document.getElementById('pfCurrentPassword').value;
      const newPass = document.getElementById('pfNewPassword').value;
      const confirmPass = document.getElementById('pfConfirmPassword').value;

      if (!currentPassword || !newPass || !confirmPass) {
        msg.textContent = 'يجب تعبئة كل حقول كلمة المرور';
        msg.style.color = 'var(--danger)';
        return;
      }
      if (newPass.length < 6) {
        msg.textContent = 'كلمة المرور الجديدة يجب أن تكون 6 أحرف على الأقل';
        msg.style.color = 'var(--danger)';
        return;
      }
      if (newPass !== confirmPass) {
        msg.textContent = 'كلمة المرور الجديدة وتأكيدها غير متطابقين';
        msg.style.color = 'var(--danger)';
        return;
      }

      btn.disabled = true;
      try {
        await window.API.apiRequest('/users/me/change-password', {
          method: 'POST',
          body: { current_password: currentPassword, new_password: newPass },
        });
        msg.textContent = 'تم تغيير كلمة المرور بنجاح';
        msg.style.color = 'var(--success)';
        document.getElementById('pfCurrentPassword').value = '';
        document.getElementById('pfNewPassword').value = '';
        document.getElementById('pfConfirmPassword').value = '';
      } catch (err) {
        msg.textContent = err.message || 'تعذّر تغيير كلمة المرور';
        msg.style.color = 'var(--danger)';
      } finally {
        btn.disabled = false;
      }
    });
  },

  async users() {
    content.innerHTML = pageHeader('المستخدمون والصلاحيات', 'الأدوار الستة وصلاحياتها الدقيقة');

    // نجيب الفروع أولاً (لازمة لقائمة الفرع بالنموذج) قبل ما نبني النموذج
    let branchesList = [];
    try {
      branchesList = await window.API.apiRequest('/branches');
    } catch (_) {
      branchesList = [];
    }

    // نجيب الأدوار مع صلاحياتها الفعلية من الباك إند - لعرضها لحظيًا لما يختار الأدمن الدور
    let rolesList = [];
    try {
      rolesList = await window.API.apiRequest('/roles');
    } catch (_) {
      rolesList = [];
    }
    const rolePermissionsMap = Object.fromEntries(
      rolesList.map((r) => [r.name, (r.permissions || []).map((p) => p.description || p.code)])
    );

    const roleOptions = [
      ['SUPER_ADMIN', 'مدير النظام'],
      ['GENERAL_MANAGER', 'المدير العام'],
      ['ACCOUNTANT', 'محاسب'],
      ['BRANCH_MANAGER', 'مدير فرع'],
      ['SALES_EMPLOYEE', 'موظف مبيعات'],
      ['WAREHOUSE_EMPLOYEE', 'أمين مخزن'],
    ];

    // نبني HTML الجدول *قبل* أي تعديل إضافي على content.innerHTML، ثم ندمج كل شي بعملية واحدة.
    // السبب: "content.innerHTML += X" يعيد بناء كامل الصفحة من الصفر (تحويل لنص وإعادة تفسير)،
    // فأي مستمع (addEventListener) رُبط قبلها يُفقد. الحل: تعيين واحد نهائي بعد تجهيز كل المحتوى.
    const usersTableHtml = await renderTable({
      endpoint: '/users',
      params: {},
      emptyText: 'لا يوجد مستخدمون',
      enrich: async () => { await getBranchesMap(); },
      columns: [
        { label: 'الاسم', key: 'full_name' },
        { label: 'البريد/الهاتف', render: (r) => esc(r.email || r.phone || '—') },
        { label: 'الدور', key: 'role_name' },
        { label: 'الفرع', render: (r) => esc((nameCache.branches || {})[r.branch_id] || (r.branch_id ? r.branch_id : 'إدارة مركزية')) },
        { label: 'مفعّل', render: (r) => (r.is_active ? 'نعم' : 'لا') },
        { label: '', render: (r) => `<button class="btn btn-ghost" data-reset-user="${esc(r.id)}" data-reset-name="${esc(r.full_name)}" style="padding:4px 10px;font-size:13.5px;">إعادة تعيين كلمة المرور</button>` },
      ],
    });

    content.insertAdjacentHTML('beforeend', `
      <div class="card" style="padding:20px;max-width:520px;margin-bottom:20px;">
        <h3 style="margin:0 0 16px;font-size:17px;">إضافة مستخدم جديد</h3>
        <div style="display:flex;flex-direction:column;gap:14px;">
          <div class="field">
            <label>الاسم الكامل</label>
            <input type="text" id="nuFullName" />
          </div>
          <div class="field">
            <label>البريد الإلكتروني (اختياري)</label>
            <input type="email" id="nuEmail" />
          </div>
          <div class="field">
            <label>رقم الهاتف (اختياري)</label>
            <input type="text" id="nuPhone" />
          </div>
          <div class="field">
            <label>كلمة المرور المبدئية (6 أحرف على الأقل)</label>
            <input type="password" id="nuPassword" minlength="6" />
          </div>
          <div class="field">
            <label>الدور</label>
            <select id="nuRole">
              ${roleOptions.map(([val, label]) => `<option value="${esc(val)}">${esc(label)}</option>`).join('')}
            </select>
          </div>
          <div id="nuRolePermissions" class="note-box" style="font-size:13.5px;line-height:1.8;"></div>
          <div class="field">
            <label>الفرع (اتركه فارغًا للإدارة المركزية)</label>
            <select id="nuBranch">
              <option value="">— إدارة مركزية / بدون فرع —</option>
              ${branchesList.map((b) => `<option value="${esc(b.id)}">${esc(b.name)}</option>`).join('')}
            </select>
          </div>
          <div id="newUserMsg" style="font-size:14.5px;"></div>
          <button type="button" class="btn btn-primary" id="newUserSaveBtn">إنشاء المستخدم</button>
        </div>
      </div>
    `);

    content.insertAdjacentHTML('beforeend', usersTableHtml);

    // عرض صلاحيات الدور المختار لحظيًا - معلوماتي فقط، لا يُعدَّل يدويًا (RBAC مبني على الدور)
    function renderRolePermissions() {
      const box = document.getElementById('nuRolePermissions');
      const selected = document.getElementById('nuRole').value;
      const perms = rolePermissionsMap[selected] || [];
      if (!perms.length) {
        box.textContent = rolesList.length
          ? 'هذا الدور بدون صلاحيات دقيقة مزروعة (أو صلاحياته إدارية عامة غير مقيّدة بقائمة محددة).'
          : 'تعذّر جلب صلاحيات الأدوار من الخادم.';
        return;
      }
      box.innerHTML = 'هذا الدور يشمل الصلاحيات التالية تلقائيًا:<br>' + perms.map((p) => `• ${esc(p)}`).join('<br>');
    }
    document.getElementById('nuRole').addEventListener('change', renderRolePermissions);
    renderRolePermissions(); // عرض صلاحيات الدور الافتراضي (أول خيار بالقائمة) فور فتح الصفحة

    document.getElementById('newUserSaveBtn').addEventListener('click', async () => {
      const msg = document.getElementById('newUserMsg');
      const btn = document.getElementById('newUserSaveBtn');
      msg.textContent = '';
      msg.style.color = '';

      const fullName = document.getElementById('nuFullName').value.trim();
      const password = document.getElementById('nuPassword').value;
      if (!fullName) {
        msg.textContent = 'الاسم الكامل مطلوب';
        msg.style.color = 'var(--danger)';
        return;
      }
      if (!password || password.length < 6) {
        msg.textContent = 'كلمة المرور مطلوبة و6 أحرف على الأقل';
        msg.style.color = 'var(--danger)';
        return;
      }

      const branchId = document.getElementById('nuBranch').value;
      btn.disabled = true;
      try {
        await window.API.apiRequest('/users', {
          method: 'POST',
          body: {
            full_name: fullName,
            email: document.getElementById('nuEmail').value.trim() || null,
            phone: document.getElementById('nuPhone').value.trim() || null,
            password: password,
            role_name: document.getElementById('nuRole').value,
            branch_id: branchId || null,
          },
        });
        msg.textContent = 'تم إنشاء المستخدم بنجاح';
        msg.style.color = 'var(--success)';
        setTimeout(() => pages.users(), 700); // إعادة رسم الصفحة بالكامل لتحديث الجدول والنموذج
      } catch (err) {
        msg.textContent = err.message || 'تعذّر إنشاء المستخدم';
        msg.style.color = 'var(--danger)';
        btn.disabled = false;
      }
    });
  },
};

async function loadKpi(path, elementId, formatter, params) {
  const el = document.getElementById(elementId);
  if (!el) return;
  try {
    const data = await window.API.apiRequest(path, { params });
    el.textContent = formatter(data);
  } catch (_) {
    el.textContent = '—';
  }
}

async function openReportPdf(reportKey) {
  const qs = new URLSearchParams(branchParam()).toString();
  const url = `${window.API.getApiBase()}/reports/${reportKey}/pdf${qs ? '?' + qs : ''}`;
  await window.aldiqqa.shell.openExternal(url);
}

async function navigateTo(pageKey) {
  currentPageKey = pages[pageKey] ? pageKey : 'overview';
  const label = document.getElementById('currentPageLabel');
  if (label) {
    label.textContent = currentPageKey === 'overview' ? '' : `/ ${PAGE_LABELS[currentPageKey] || ''}`;
  }
  // نصفّر زر "رجوع" بالشريط العلوي قبل كل تنقّل - الصفحات اللي تحتاجه تفعّله من جديد بنفسها
  // عبر pageHeader(...، backTo)، وهكذا يبقى مخفيًا تلقائيًا بأي صفحة ما تمرّر backTo
  const hubBackBtn = document.getElementById('hubBackBtn');
  if (hubBackBtn) hubBackBtn.style.display = 'none';
  const handler = pages[pageKey] || pages.overview;
  await handler();
}

function setBranchFilter(branchId) {
  currentBranchId = branchId || '';
  nameCache.branches = null; // إعادة تحميل عند تغيير الفرع (احتياطي بسيط، غير مكلف)
}

window.Router = { navigateTo, setBranchFilter, getCurrentPage: () => currentPageKey, pages: Object.keys(pages) };
