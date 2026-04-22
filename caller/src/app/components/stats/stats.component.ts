import { Component, OnInit, OnDestroy, inject } from '@angular/core'
import { Subscription } from 'rxjs'
import {
    WebsocketService,
    StatsMessage,
    QueueUpdateMessage,
    WorkerStatus,
    ResultMessage,
    NotFoundMessage,
} from '../../services/websocket.service'

@Component({
    selector: 'app-stats',
    standalone: true,
    templateUrl: './stats.component.html',
    styleUrl: './stats.component.css',
})
export class StatsComponent implements OnInit, OnDestroy {
    private ws = inject(WebsocketService)
    status: 'Working' | 'Inactive' = 'Inactive'
    workers = 0
    queueLen = 0
    activeHashes: string[] = []
    workersStatus: WorkerStatus[] = []
    private sub = new Subscription()

    get sortedWorkers(): WorkerStatus[] {
        return [...this.workersStatus].sort((a, b) => {
            if (a.status === b.status) return 0
            return a.status === 'working' ? -1 : 1
        })
    }

    ngOnInit(): void {
        this.sub.add(
            this.ws.stats$.subscribe((msg: StatsMessage) => {
                this.status = msg.status
                this.workers = msg.workers
                this.queueLen = msg.queue_len
                this.activeHashes = msg.active_hashes
                this.workersStatus = msg.workers_status ?? []
            })
        )
        this.sub.add(
            this.ws.status$.subscribe(msg => {
                this.status = msg.status
            })
        )
        this.sub.add(
            this.ws.queueUpdate$.subscribe((msg: QueueUpdateMessage) => {
                this.queueLen = msg.queue.length
            })
        )
        this.sub.add(
            this.ws.result$.subscribe((msg: ResultMessage) => {
                this.activeHashes = this.activeHashes.filter(
                    h => h !== msg.hash
                )
            })
        )
        this.sub.add(
            this.ws.notFound$.subscribe((msg: NotFoundMessage) => {
                this.activeHashes = this.activeHashes.filter(
                    h => h !== msg.hash
                )
            })
        )
    }

    ngOnDestroy(): void {
        this.sub.unsubscribe()
    }
}
