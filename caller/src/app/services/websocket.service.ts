import { Injectable } from '@angular/core'
import { Subject, Observable } from 'rxjs'
import { filter, map } from 'rxjs/operators'

export interface ResultMessage {
    type: 'result'
    hash: string
    solution: string
    cached?: boolean
}

export interface StatusMessage {
    type: 'status'
    status: 'Working' | 'Inactive'
}

export interface InfoMessage {
    type: 'info'
    msg: string
}

export interface QueueItem {
    index: number
    md5: string
}

export interface QueueUpdateMessage {
    type: 'queue_update'
    queue: QueueItem[]
}

export interface WorkerStatus {
    status: 'working' | 'idle'
    hash?: string
}

export interface StatsMessage {
    type: 'stats'
    workers: number
    workers_status: WorkerStatus[]
    queue_len: number
    queue_details: QueueItem[]
    active_hashes: string[]
    status: 'Working' | 'Inactive'
}

export interface NotFoundMessage {
    type: 'not_found'
    hash: string
    msg: string
}

export interface HistoryMessage {
    type: 'history'
    data: Record<string, string>
}

export type ServerMessage =
    | ResultMessage
    | StatusMessage
    | InfoMessage
    | QueueUpdateMessage
    | StatsMessage
    | NotFoundMessage
    | HistoryMessage

@Injectable({
    providedIn: 'root',
})
export class WebsocketService {
    private socket: WebSocket | null = null
    private messagesSubject = new Subject<ServerMessage>()
    private connectedSubject = new Subject<boolean>()

    messages$ = this.messagesSubject.asObservable()
    connected$ = this.connectedSubject.asObservable()

    result$ = this.ofType<ResultMessage>('result')
    status$ = this.ofType<StatusMessage>('status')
    info$ = this.ofType<InfoMessage>('info')
    queueUpdate$ = this.ofType<QueueUpdateMessage>('queue_update')
    stats$ = this.ofType<StatsMessage>('stats')
    notFound$ = this.ofType<NotFoundMessage>('not_found')
    history$ = this.ofType<HistoryMessage>('history')

    connect(url: string): void {
        this.disconnect()

        this.socket = new WebSocket(url)

        this.socket.onopen = () => {
            this.socket?.send('client')
            this.connectedSubject.next(true)
        }

        this.socket.onmessage = (event: MessageEvent) => {
            try {
                const message: ServerMessage = JSON.parse(event.data)
                this.messagesSubject.next(message)
            } catch {
                // Ignore non-JSON messages
            }
        }

        this.socket.onclose = () => {
            this.connectedSubject.next(false)
        }

        this.socket.onerror = () => {
            this.connectedSubject.next(false)
        }
    }

    disconnect(): void {
        if (this.socket) {
            this.socket.close()
            this.socket = null
        }
    }

    crack(md5: string): void {
        this.send(`crack ${md5}`)
    }

    setMode(mode: 'mode_light' | 'mode_medium' | 'mode_heavy'): void {
        this.send(mode)
    }

    stopAuto(): void {
        this.send('stop_auto')
    }

    stopAll(): void {
        this.send('stop_all')
    }

    requestHistory(): void {
        this.send('history')
    }

    private send(message: string): void {
        if (this.socket?.readyState === WebSocket.OPEN) {
            this.socket.send(message)
        }
    }

    private ofType<T extends ServerMessage>(type: T['type']): Observable<T> {
        return this.messages$.pipe(
            filter(msg => msg.type === type),
            map(msg => msg as T)
        )
    }
}
