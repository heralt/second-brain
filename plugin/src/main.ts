import {Plugin, Notice} from "obsidian"

export default class SecondBrain extends Plugin {
    onload(){
        new Notice("Second Brain is geladen!")
    }

    onunload() {
        console.log("Second Brain is uitgeschakeld")
    }
}