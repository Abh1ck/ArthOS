import { useEffect, useState } from 'react'
import { toast } from 'sonner'
import { FileImage, ShieldCheck, Upload } from 'lucide-react'
import { Button, Panel, Status } from '../components/ui'
import { useDemoStore } from '../store/useDemoStore'
import { PageHeader } from './shared'

export function SecurityPage() {
  const [file, setFile] = useState<File | null>(null)
  const [imageUrl, setImageUrl] = useState('')
  const receipts = useDemoStore((state) => state.data.receipts)
  const addReceiptForReview = useDemoStore((state) => state.addReceiptForReview)
  const chooseFile = (selected?: File) => {
    if (!selected) return
    if (imageUrl) URL.revokeObjectURL(imageUrl)
    setFile(selected)
    setImageUrl(URL.createObjectURL(selected))
  }
  useEffect(() => () => {
    if (imageUrl) URL.revokeObjectURL(imageUrl)
  }, [imageUrl])
  return <div className="page-stack">
    <PageHeader eyebrow="PAYMENT SECURITY" title="Review receipts with care." subtitle="A safe place to preview evidence and flag items for human review." />
    <div className="security-warning"><ShieldCheck size={18} /><div><strong>Receipt verification is not available in this frontend prototype.</strong><p>Uploaded files are previewed locally only. No authenticity checks, OCR or fraud detection are performed.</p></div></div>
    <div className="dashboard-lower-grid security-grid"><Panel title="Receipt image upload"><label className="upload-zone"><input type="file" accept="image/*" onChange={(event) => chooseFile(event.target.files?.[0])} /><span className="upload-icon"><Upload size={19} /></span><strong>Choose a receipt image</strong><span>JPG, PNG or WebP · preview stays in this browser</span><span className="button button-secondary"><FileImage size={15} /> Browse files</span></label>{imageUrl && <div className="receipt-preview"><img src={imageUrl} alt="Selected receipt preview" /><div><strong>{file?.name}</strong><small>{file ? `${Math.round(file.size / 1024)} KB · Local preview` : 'Local preview'}</small><button className="table-action" onClick={() => { if (!file) return; addReceiptForReview(file.name); toast.success('Added to shared demo review history; not verified') }}>Add to review history</button></div></div>}</Panel>
      <Panel title="Extracted information"><div className="not-verified"><ShieldCheck size={20} /><strong>Not verified</strong><span>Automated extraction is unavailable</span></div><div className="extraction-fields"><div><span>Merchant</span><b>—</b></div><div><span>Amount</span><b>—</b></div><div><span>Date</span><b>—</b></div><div><span>Reference</span><b>—</b></div><div><span>Verification state</span><b>Human review required</b></div></div><Button variant="secondary" onClick={() => toast.info('Verification controls are not connected in this demo')}>Mark for manual review</Button></Panel></div>
    <Panel title="Receipt review history"><div className="table-scroll"><table><thead><tr><th>File</th><th>Added</th><th>Review status</th><th>Verification</th></tr></thead><tbody>{receipts.map((item) => <tr key={item.id}><td><strong>{item.filename}</strong></td><td>{item.addedAt}</td><td><Status>{item.status}</Status></td><td><span className="muted-text">{item.verification} · demo only</span></td></tr>)}</tbody></table></div></Panel>
  </div>
}
